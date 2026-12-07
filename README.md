## brother\_ql\_web

This is a web service to print labels on Brother QL label printers.

You need Python 3 for this software to work.

![Screenshot](./screenshots/Label-Designer_Desktop.png)

The web interface is [responsive](https://en.wikipedia.org/wiki/Responsive_web_design).
There's also a screenshot showing [how it looks on a smartphone](./screenshots/Label-Designer_Phone.png)

### Additional Features

* Print text as QR Code
  * Add text to QR Code
  * Change size of QR Code
  * Sync QRCode Text to Label Text
    * Toggle on - 'Label text' will be the same as the 'QR Text'.
* Upload files to print
  * .pdf, .png and .jpg files
  * automatically convertion to black/white image
* Change print color for black/white/red labels
* Print lables multiple times
  * Cut every label
  * Cut only after the last label
* Migrated GUI to Bootstrap 4
* Make preview for round labels.. round
* New function:
  * Upload
    * Includes support for merging an uploaded csv file with data from a Google Sheets spreadsheet.
    * Two workflows:
      * Direct print from CSV file: parses the uploaded csv file, asks for print settings, then sends the labels directly to the configured label printer.
      * Merge CSV IDs with Goggle Sheets data:  parses the uploaded csv file, asks for print settings, merges the CSV with Google Sheets data, then send the merged labels to the configured label printer.
    * CSV file example #1:
      * Column 1 name: inventory_id
    * CSV file example #2:
      * Column 1 name: qr_text
      * Column 2 name: label_text
    * CSV file notes:
      * (By default) Column 1 is used for: 'QR Text'.
      * (By default) Column 2 is used for: 'label text'.
      * If only one column is specified, the single column with bused for both 'QR Text' and 'label text'.

### Installation

This installation manual requires only a default installation of Debian 10 (Buster).
Install prerequisites:

    apt install fontconfig python3-venv python3-pip git poppler-utils

Get the code:

    cd /opt
    git clone https://github.com/tbnobody/brother_ql_web.git

Build the venv and install the requirements:

    cd /opt/brother_ql_web
    python3 -m venv .venv
    source /opt/brother_ql_web/.venv/bin/activate
    pip install -r requirements.txt

### Configuration file

Create a directory called 'instance', a file called 'application.py' and adjust the values to match your needs.

    mkdir /opt/brother_ql_web/instance
    touch /opt/brother_ql_web/instance/application.py

E.g.

```
    """
    User specific application settings
    """
    import logging
    PRINTER_MODEL = 'QL-820NWB'
    PRINTER_PRINTER = 'tcp://192.168.1.33:9100'
    ...
    GSHEET_SHEET_NAME = 'inventory'
    # Default columns to inject ONLY when using the Google Sheets workflow (Option 1)
    GSHEET_DEFAULT_COLUMNS = ['label_text', 'inventory_id', 'specifications']
```

### Startup

To start the server, run `./run.py`.

### Automatic startup using systemd service

Copy service file, reload system, enable and start the service

    cp /opt/brother_ql_web/systemd/brother_ql_web.service /etc/systemd/system
    systemctl daemon-reload
    systemctl enable brother_ql_web
    systemctl start brother_ql_web

### Usage

Once it's running, access the web interface by opening the page with your browser.
If you run it on your local machine, go to <http://localhost:8013>.
You will then be forwarded by default to the interactive web gui located at `/labeldesigner`.

All in all, the web server offers:

* a Web GUI allowing you to print your labels at `/labeldesigner`,
* an API at `/api/print/text?text=Your_Text&font_size=100&font_family=Minion%20Pro%20(%20Semibold%20)`
  to print a label containing 'Your Text' with the specified font properties.

### API Example (python)

    #!/usr/bin/python3
    import requests

    # Print a simple text label
    url = "http://brother_ql_printer.lan:5000/labeldesigner/api/print"
    params = {
        'qrtext': 'API\nqrtest',
        'text': 'API\ntest',
        'font_family': 'Liberation Mono',
        'font_style':  'Regular',
        'font_size':   43, # use 37 for 'qrcode_text'
        'label_size':  '23x23',
        'align':       'center',
        'orientation': 'standard',
        'margin_top':    20,
        'margin_bottom': 20,
        'margin_left':   20,
        'margin_right':  20,
        'print_type':    'text', # valid values: 'text', 'qrcode', 'qrcode_text' and 'image'.
        'qrcode_size':   6,
        'qrcode_correction': 'L',
        'image_bw_threshold': 70,
        'image_mode': 'grayscale',
        'print_count': 1,
        'line_spacing': 100,
        'cut_once': 0
    }

    response = requests.get(url, params=params)

    if response.status_code == 200:
        print(response.json())
    else:
        print(f"Error {response.status_code}: {response.text}")

### License

This software is published under the terms of the GPLv3, see the LICENSE file in the repository.

Parts of this package are redistributed software products from 3rd parties. They are subject to different licenses:

* [Bootstrap](https://github.com/twbs/bootstrap), MIT License
* [Font Awesome](https://github.com/FortAwesome/Font-Awesome), CC BY 4.0 License
* [jQuery](https://github.com/jquery/jquery), MIT License
