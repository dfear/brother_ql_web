import io
import sys
import csv
import requests
import gspread
import pandas as pd
import numpy as np

from flask import current_app, render_template, request, make_response, flash, url_for

from brother_ql.devicedependent import label_type_specs, label_sizes, two_color_support
from brother_ql.devicedependent import ENDLESS_LABEL, DIE_CUT_LABEL, ROUND_DIE_CUT_LABEL

from . import bp
from app.utils import convert_image_to_bw, convert_image_to_grayscale, pdffile_to_image, imgfile_to_image, image_to_png_bytes
from app import FONTS

from .label import SimpleLabel, LabelContent, LabelOrientation, LabelType
from .printer import PrinterQueue

debug_mode = False  # Set to True to enable debug output

def get_inventory_data():
    gc = gspread.service_account(filename=current_app.config['GSPREAD_JSON_KEY'])
    sheet = gc.open_by_key(current_app.config['GSHEET_SPREADSHEET_ID'])
    worksheet = sheet.worksheet(current_app.config['GSHEET_SHEET_NAME'])
    return worksheet.get_all_records()

def process_label_data(inventory_list, filter_ids):
    df = pd.DataFrame(inventory_list)
    filtered_df = df[df["inventory_id"].astype(str).isin(filter_ids)].copy()

    if filtered_df.empty:
        return filtered_df

    new_cols = (filtered_df['specifications']
                .str.split(';', expand=True)
                .apply(lambda x: x.str.strip()))

    new_cols.columns = [f'spec_{i+1}' for i in range(len(new_cols.columns))]
    filtered_df = pd.concat([filtered_df, new_cols], axis=1)

    for col in ['spec_1', 'spec_2', 'spec_4', 'spec_5']:
        if col not in filtered_df.columns:
            filtered_df[col] = ''

    # Define conditions
    conditions = [
        filtered_df['part_type_level_2'] == 'RESISTORS - FIXED',
        filtered_df['part_type_level_2'] == 'CAPACITORS',
        filtered_df['part_type_level_2'] == 'DIODES',
        filtered_df['part_type_level_2'] == 'TRANSISTORS',
        filtered_df['part_type_level_2'] == 'MOSFETS',
        filtered_df['part_type_level_3'] == 'ESD FILTER / FERRITE BEAD'
        # Add diode, transistor, mosfet conditions here...
    ]
    # Define corresponding choices
    choices = [
        # Resistor format
        filtered_df['inventory_id'].astype(str) + "\n" + filtered_df['spec_1'] + "  " + filtered_df['spec_2'] + "\n" + filtered_df['spec_4'] + "  " + filtered_df['spec_5'],

        # Capacitor format
        filtered_df['inventory_id'].astype(str) + "\n" + filtered_df['spec_1'] + "  " + filtered_df['spec_2'] + "\n" + filtered_df['spec_4'] + "  " + filtered_df['spec_5'],

        # Diode format
        filtered_df['inventory_id'].astype(str) + "\n" + filtered_df['spec_1'] + "  " + filtered_df['spec_3'] + "\n" + filtered_df['spec_4'] + "  " + filtered_df['spec_5'],

        # Transistor format
        filtered_df['inventory_id'].astype(str) + "\n" + filtered_df['spec_2'] + "  " + filtered_df['spec_3'] + "\n" + filtered_df['spec_1'] + "  " + filtered_df['spec_4'],

        # MOSFET format
        filtered_df['inventory_id'].astype(str) + "\n" + filtered_df['spec_1'] + "  " + filtered_df['spec_2'] + "\n" + filtered_df['spec_3'] + "  " + filtered_df['spec_5'],

        # ESD FILTER / FERRITE BEAD'format
        filtered_df['inventory_id'].astype(str) + "\n" + filtered_df['spec_1'] + "\n" + filtered_df['spec_3'] + "  " + filtered_df['spec_4']

        # ... Add choices for diode, transistor, mosfet here
    ]

    # T'default' handler. Handle any row that didn't match the conditions
    filtered_df['label_text'] = np.select(
        conditions,
        choices,
        #default=filtered_df['inventory_id'].astype(str) + "\nGeneric Part"
        default=filtered_df['inventory_id'].astype(str)
    )

    # filtered_df.loc[is_resistor, 'label_text'] = (
    #     filtered_df['inventory_id'].astype(str) + "\n" +
    #     filtered_df['spec_1'] + "  " +
    #     filtered_df['spec_2'] + "\n" +
    #     filtered_df['spec_4']
    # )

    # filtered_df.loc[is_capacitor, 'label_text'] = (
    #     filtered_df['inventory_id'].astype(str) + "\n" +
    #     filtered_df['spec_1'] + "  " + filtered_df['spec_2'] + "\n" +
    #     filtered_df['spec_4']
    # )

    # debug
    if debug_mode:
        #print(filtered_df[['label_text']])
        print(filtered_df)
        #sys.exit(0)

    return filtered_df

def _print_label_rows(rows, font_size, copies, label_type, label_config):
    """Send non-empty label rows to the printer and collect counts and unique errors."""
    success_count = 0
    fail_count = 0
    errors = []

    for label_text, qr_text in rows:
        has_label = label_text is not None and str(label_text).strip() != ""
        has_qr = qr_text is not None and str(qr_text).strip() != ""
        if not (has_label or has_qr):
            fail_count += 1
            continue

        ok, error_msg = send_to_printer(
            "" if label_text is None else str(label_text),
            "" if qr_text is None else str(qr_text),
            font_size,
            copies,
            label_type,
            label_config,
        )
        if ok:
            success_count += 1
        else:
            fail_count += 1
            if error_msg and error_msg not in errors:
                errors.append(error_msg)

    return success_count, fail_count, errors


def process_direct_print(stream, column_name_label, column_name_qrcode, font_size, copies, label_type, label_config):
    """Parse an uploaded CSV and send each row directly to the printer API."""
    csv_reader = csv.DictReader(stream)

    if not csv_reader.fieldnames or column_name_label not in csv_reader.fieldnames or column_name_qrcode not in csv_reader.fieldnames:
        raise ValueError(
            f"Column '{column_name_label}' or '{column_name_qrcode}' not found in the uploaded CSV. "
            f"Available columns: {', '.join(csv_reader.fieldnames or ['None'])}"
        )

    rows = (
        (row.get(column_name_label), row.get(column_name_qrcode))
        for row in csv_reader
    )
    return _print_label_rows(rows, font_size, copies, label_type, label_config)


def process_master_inventory(stream, column_name_label, column_name_qrcode, font_size, copies, label_type, label_config):
    """Fetch the Google Sheets inventory, merge with CSV IDs, and print matching labels."""
    csv_reader = csv.reader(stream)
    filter_ids = [str(row[0]).strip() for row in csv_reader if row]

    if not filter_ids:
        raise ValueError("Uploaded CSV is empty.")

    try:
        inventory_data = get_inventory_data()
    except Exception as e:
        raise ValueError(f"Error communicating with Google Sheets API: {str(e)}") from e

    filtered_df = process_label_data(inventory_data, filter_ids)

    if filtered_df.empty:
        raise ValueError("No matching inventory IDs were found in the Google Sheet.")

    rows = []
    for index, row in filtered_df.iterrows():
        label_text = row.get(column_name_label)
        qr_text = row.get(column_name_qrcode)

        if debug_mode:
            print(f"Processing row {index}: label_text='{label_text}', qr_text='{qr_text}'")
            sys.exit(0)

        rows.append((
            None if pd.isna(label_text) else label_text,
            None if pd.isna(qr_text) else qr_text,
        ))

    return _print_label_rows(rows, font_size, copies, label_type, label_config)


def send_to_printer(label_text, qr_text, font_size, copies, label_type, label_config):
    """Send a single label print request to the printer API and check JSON success."""
    params = {
        'text': label_text,
        'qrtext': qr_text,
        'font_family': label_config["label_font_family"],
        'font_style':  label_config["label_font_style"],
        'font_size':   font_size,
        'label_size':  label_config["label_size"],
        'align':       label_config["label_font_alignment"],
        'orientation': label_config["label_orientation"],
        'margin_top':    label_config["label_margin_top"],
        'margin_bottom': label_config["label_margin_bottom"],
        'margin_left':   label_config["label_margin_left"],
        'margin_right':  label_config["label_margin_right"],
        'print_type':    label_type,
        'qrcode_size':   label_config["label_qr_size"],
        'qrcode_correction': 'L',
        'image_bw_threshold': 70,
        'image_mode': 'grayscale',
        'print_count': copies,
        'line_spacing': label_config["label_line_spacing"],
        'cut_once': 0
    }

    try:
        printer_url = url_for('labeldesigner.print_text', _external=True)
        response = requests.get(printer_url, params=params, timeout=30)
    except requests.exceptions.RequestException as e:
        error_msg = f"Printer connection failed: {e}"
        current_app.logger.error(error_msg)
        return False, error_msg

    if response.status_code != 200:
        error_msg = f"Printer API returned HTTP {response.status_code}"
        current_app.logger.error(error_msg)
        return False, error_msg

    try:
        payload = response.json()
    except ValueError:
        error_msg = "Printer API returned invalid JSON response"
        current_app.logger.error(error_msg)
        return False, error_msg

    if not isinstance(payload, dict) or not payload.get('success'):
        error_msg = (payload.get('message') if isinstance(payload, dict) else None) or "Printer API reported failure"
        current_app.logger.error("Print failed: %s", error_msg)
        return False, error_msg

    return True, None