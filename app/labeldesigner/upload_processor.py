import io
import sys
import csv
import requests
import gspread
import pandas as pd
import numpy as np

debug_mode = False  # Set to True to enable debug output

def get_inventory_data():
    gc = gspread.service_account(filename=config.GSPREAD_JSON_KEY)
    sheet = gc.open_by_key(config.SPREADSHEET_ID)
    worksheet = sheet.worksheet(config.SHEET_NAME)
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

def process_direct_print(stream, column_name_label, column_name_qrcode, font_size, copies, label_type, **kwargs):
    # Logic to parse the uploaded CSV and fire the API payload

    csv_reader = csv.DictReader(stream)

    if not csv_reader.fieldnames or column_name_label not in csv_reader.fieldnames or column_name_qrcode not in csv_reader.fieldnames:
            return render_index_with_error(f"Column '{column_name_label}' or '{column_name_qrcode}' not found in the uploaded CSV. Available columns: {', '.join(csv_reader.fieldnames or ['None'])}")

    for row in csv_reader:
        label_text = row.get(column_name_label)
        qr_text = row.get(column_name_qrcode)

        #print(f"Processing row: label_text='{label_text}', qr_text='{qr_text}'")  # Debugging output
        #sys.exit(0)  # Stop after first row for debugging

        if label_text or qr_text and str(label_text).strip() != "" or str(qr_text).strip() != "":
            if send_to_printer(str(label_text), str(qr_text), font_size, copies, label_type, label_size, label_shape, label_orientation, label_print_colour, label_font_family, label_font_style, label_font_alignment, label_line_spacing, label_qr_size, label_margin_top, label_margin_bottom, label_margin_left, label_margin_right):
                success_count += 1
            else:
                fail_count += 1
        else:
            fail_count += 1

    # Return the success/fail data
    return success_count, fail_count

def process_master_inventory(stream, column_name_label, column_name_qrcode, font_size, copies, label_type, **kwargs):
    # Logic to fetch the "Inventory" sheet, merge with CSV, and fire the API payload

    success_count = 0
    fail_count = 0

    csv_reader = csv.reader(stream)
    filter_ids = [str(row[0]).strip() for row in csv_reader if row]

    if not filter_ids:
        return render_index_with_error("Uploaded CSV is empty.")

    try:
        inventory_data = get_inventory_data()
    except Exception as e:
        return render_index_with_error(f"Error communicating with Google Sheets API: {str(e)}")

    filtered_df = process_label_data(inventory_data, filter_ids)

    if filtered_df.empty:
        return render_index_with_error("No matching inventory IDs were found in the Google Sheet.")

    for index, row in filtered_df.iterrows():
        label_text = row.get(column_name_label)
        qr_text = row.get(column_name_qrcode)

        if debug_mode:
                print(f"Processing row {index}: label_text='{label_text}', qr_text='{qr_text}'")  # Debugging output
                sys.exit(0)  # Stop after first row for debugging

        if pd.notna(label_text) and str(label_text).strip() != "":
            if send_to_printer(str(label_text), str(qr_text), font_size, copies, label_type, label_size, label_shape, label_orientation, label_print_colour, label_font_family, label_font_style, label_font_alignment, label_line_spacing, label_qr_size, label_margin_top, label_margin_bottom, label_margin_left, label_margin_right):
                success_count += 1
            else:
                fail_count += 1
        else:
            fail_count += 1

    # Return the success/fail data
    return success_count, fail_count