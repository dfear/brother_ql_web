"""
This are the default settings. (DONT CHANGE THIS FILE)
Adjust your settings in 'instance/application.py'
"""

import os
import logging

basedir = os.path.abspath(os.path.dirname(__file__))

class Config(object):
    DEBUG = False
    LOG_LEVEL = logging.WARNING

    SERVER_PORT = 8013
    SERVER_HOST = '0.0.0.0'

    PRINTER_MODEL = 'QL-500'
    PRINTER_PRINTER = 'file:///dev/usb/lp1'

    LABEL_DEFAULT_ORIENTATION = 'standard'
    LABEL_DEFAULT_SHAPE = '' # VALID values: RECT, SQUARE.
    LABEL_DEFAULT_SIZE = '62'
    LABEL_DEFAULT_FONT_SIZE = 70
    LABEL_DEFAULT_QR_SIZE = 10
    LABEL_DEFAULT_LINE_SPACING = 100
    LABEL_DEFAULT_FONT_FAMILY = 'DejaVu Serif'
    LABEL_DEFAULT_FONT_STYLE = 'Book'

    IMAGE_DEFAULT_MODE = 'grayscale'
    IMAGE_DEFAULT_BW_THRESHOLD = 70

    LABEL_DEFAULT_MARGIN_TOP = 24
    LABEL_DEFAULT_MARGIN_BOTTOM = 24
    LABEL_DEFAULT_MARGIN_LEFT = 35
    LABEL_DEFAULT_MARGIN_RIGHT = 35

    LABEL_DEFAULT_PRINT_COLOUR = ''
    LABEL_DEFAULT_FONT_ALIGNMENT = 'left'
    LABEL_DEFAULT_ERROR_CORRECTION = ''

    FONT_FOLDER = ''

    # ==========================================
    # Google Sheets Configuration
    # ==========================================
    GSPREAD_JSON_KEY = '' # path to service_account.json
    GSHEET_SPREADSHEET_ID = ''
    GSHEET_SHEET_NAME = ''
    GSHEET_DEFAULT_COLUMNS = []

    # ==========================================
    # Default Print Settings (Step 2)
    # ==========================================
    CSV_UPLOAD_DEFAULT_WORKFLOW = 'direct_print'  # Sets Option 2 as the default
    CSV_UPLOAD_DEFAULT_COLUMN_NAME_LT = 'label_text'
    CSV_UPLOAD_DEFAULT_COLUMN_NAME_QRT = 'inventory_id'
    CSV_UPLOAD_DEFAULT_FONT_SIZE = 48 # Default font size for labels
    CSV_UPLOAD_DEFAULT_COPIES = 1
    CSV_UPLOAD_DEFAULT_LABEL_TYPE = 'qrcode_text' # default for inventory labels