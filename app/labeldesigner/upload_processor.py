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

def process_direct_print(csv_file):
    # Logic to parse the uploaded CSV and fire the API payload
    # Return the success/fail data
    pass

def process_master_inventory(csv_file):
    # Logic to fetch the "Inventory" sheet, merge with CSV, and fire the API payload
    # Return the success/fail data
    pass