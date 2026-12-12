# ChatGPT was used to discuss overall implementation approaches and debugging.
# The final implementation was reviewed and adapted by the author.

from flask import Flask, render_template, request, jsonify, redirect
from helpers import (
    validate_wgs_dd,
    validate_wgs_dms,
    validate_utm,
    convert_dd_to_dms,
    convert_dms_to_dd,
    convert_wgs_to_utm,
    convert_utm_to_wgs
)

app = Flask(__name__)


@app.route("/")
def index():
    return redirect("/convert") # homepage will be implemented in the future


@app.route("/convert", methods=["GET", "POST"])
def convert():
    if request.method == "POST":
        if not request.is_json:
            return jsonify({"error": "Content-Type must be application/json"}), 415 # Request must be JSON
        
        data = request.get_json(silent=True) # Making sure Flask doesn't return the default error

        # Checking if valid JSON
        if data is None:
            return jsonify({"error": "Invalid or empty JSON request"}), 400
        if not isinstance(data, dict):
            return jsonify({"error": "JSON request must be an object"}), 400
        
        
        convertID = data.get("convertID") # Using .get() to prevent KeyError

        # Making sure convertID exists and in String type
        if not isinstance(convertID, str):
            return jsonify({"error": "Missing or invalid conversion ID"}), 400

        required_fields = {
            "WGS_DD": ["WGS_Lat", "WGS_Long"],
            "WGS_DMS": ["WGS_Lat_D", "WGS_Lat_M", "WGS_Lat_S",
                       "WGS_Long_D", "WGS_Long_M", "WGS_Long_S"],
            "UTM": ["UTM_X", "UTM_Y", "UTM_Zone", "UTM_hemisphere"]
        }

        # convertID must be a required fields dictionary key
        if convertID not in required_fields:
            return jsonify({"error": "Invalid conversion ID"}), 400
        
        missing_fields = [field for field in required_fields[convertID] if field not in data] # Missing field value is a list of required field(s) that don't exist in data.

        if missing_fields:
            return jsonify({
                "error": "Missing required fields",
                "fields": missing_fields # Missing fields display hasn't been implemented on the UI yet.
            }), 400

        warnings = [] # Initializing warnings that will be included to the successful request

        match convertID:
            case "WGS_DD":
                WGS_Lat = data["WGS_Lat"]
                WGS_Long = data["WGS_Long"]            
                try:
                    validate = validate_wgs_dd(WGS_Lat, WGS_Long)
                except ValueError:
                    return jsonify({"error": "Input is invalid"}), 400

                if validate:
                    return jsonify({"error": validate}), 400

                WGS_Lat_D, WGS_Lat_M, WGS_Lat_S = convert_dd_to_dms(WGS_Lat)
                WGS_Long_D, WGS_Long_M, WGS_Long_S = convert_dd_to_dms(WGS_Long)

                utm_result = convert_wgs_to_utm(WGS_Lat, WGS_Long)
                
                if utm_result is None: # Checking whether coordinate is in the supported range.
                    warnings.append("Latitude is outside the supported range. UTM conversion cannot be done.")

                    UTM_X = UTM_Y = UTM_Zone = UTM_hemisphere = None

                else:
                    UTM_X, UTM_Y, UTM_Zone, UTM_hemisphere = utm_result

                return jsonify({
                    "WGS_Lat_D": WGS_Lat_D,
                    "WGS_Lat_M": WGS_Lat_M,
                    "WGS_Lat_S": WGS_Lat_S,
                    "WGS_Long_D": WGS_Long_D,
                    "WGS_Long_M": WGS_Long_M,
                    "WGS_Long_S": WGS_Long_S,
                    "UTM_X": UTM_X,
                    "UTM_Y": UTM_Y,
                    "UTM_Zone" : UTM_Zone,
                    "UTM_hemisphere": UTM_hemisphere,
                    "warnings": warnings
                })
            case "WGS_DMS":
                WGS_Lat_D = data["WGS_Lat_D"]
                WGS_Lat_M = data["WGS_Lat_M"]
                WGS_Lat_S = data["WGS_Lat_S"]
                WGS_Long_D = data["WGS_Long_D"]
                WGS_Long_M = data["WGS_Long_M"]
                WGS_Long_S = data["WGS_Long_S"]
                try:
                    validate = validate_wgs_dms(WGS_Lat_D, WGS_Lat_M, WGS_Lat_S, WGS_Long_D, WGS_Long_M, WGS_Long_S)
                except ValueError:
                    return jsonify({"error": "Input is invalid"}), 400

                if validate:
                    return jsonify({"error": validate}), 400

                WGS_Lat = convert_dms_to_dd(WGS_Lat_D, WGS_Lat_M, WGS_Lat_S)
                WGS_Long = convert_dms_to_dd(WGS_Long_D, WGS_Long_M, WGS_Long_S)

                utm_result = convert_wgs_to_utm(WGS_Lat, WGS_Long)
                                
                if utm_result is None: # Checking whether coordinate is in the supported range.
                    warnings.append("Latitude is outside the supported range. UTM conversion cannot be done.")

                    UTM_X = UTM_Y = UTM_Zone = UTM_hemisphere = None

                else:
                    UTM_X, UTM_Y, UTM_Zone, UTM_hemisphere = utm_result
                
                return jsonify({
                    "WGS_Lat": WGS_Lat,
                    "WGS_Long": WGS_Long,
                    "UTM_X": UTM_X,
                    "UTM_Y": UTM_Y,
                    "UTM_Zone" : UTM_Zone,
                    "UTM_hemisphere": UTM_hemisphere,
                    "warnings": warnings
                })
            case "UTM":
                UTM_X = data["UTM_X"]
                UTM_Y = data["UTM_Y"]
                UTM_Zone = data["UTM_Zone"]
                UTM_hemisphere = data["UTM_hemisphere"]
                try:
                    validate = validate_utm(UTM_X, UTM_Y, UTM_Zone, UTM_hemisphere)
                except ValueError:
                    return jsonify({"error": "Input is invalid"}), 400

                if validate:
                    return jsonify({"error": validate}), 400

                WGS_Lat, WGS_Long = convert_utm_to_wgs(UTM_X, UTM_Y, UTM_Zone, UTM_hemisphere)

                WGS_Lat_D, WGS_Lat_M, WGS_Lat_S = convert_dd_to_dms(WGS_Lat)
                WGS_Long_D, WGS_Long_M, WGS_Long_S = convert_dd_to_dms(WGS_Long)
                
                return jsonify({
                    "WGS_Lat": WGS_Lat,
                    "WGS_Long": WGS_Long,
                    "WGS_Lat_D": WGS_Lat_D,
                    "WGS_Lat_M": WGS_Lat_M,
                    "WGS_Lat_S": WGS_Lat_S,
                    "WGS_Long_D": WGS_Long_D,
                    "WGS_Long_M": WGS_Long_M,
                    "WGS_Long_S": WGS_Long_S,
                    "warnings": warnings
                })
            case _:
                return jsonify({"error": "Invalid conversion ID"}), 400
    else:
        return render_template("index.html")

if __name__ == "__main__":
    app.run(debug=False) # Development server only.
