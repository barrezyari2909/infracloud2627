from flask import Flask
from flask import request
from flask import render_template
import os
from datetime import datetime

microweb_app = Flask(__name__)

microweb_app.config['TEMPLATES_AUTO_RELOAD'] = True

@microweb_app.route("/")
def main():
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return render_template("index.html", tijd=datetime.now().strftime("%d-%m-%Y %H:%M:%S"))

if __name__ == "__main__":
    microweb_app.run(debug=True, host="0.0.0.0", port=5050)
    