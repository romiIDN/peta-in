# ChatGPT was used to discuss implementation approaches and debugging.
# The final implementation was reviewed and adapted by the author.

from app import app


def test_missing_id():
    with app.test_client() as client:
        response = client.post(
            "/convert",
            json={}
        )

        assert response.status_code == 400

def test_unknown_id():
    with app.test_client() as client:
        response = client.post(
            "/convert",
            json={
                "convertID": "Unknown"
            }
        )

        assert response.status_code == 400

def test_missing_coordinate():
    with app.test_client() as client:
        response = client.post(
            "/convert",
            json={
                "convertID": "WGS_DD",
                "WGS_Lat": "-7"
            }
        )

        assert response.status_code == 400
        assert response.json["fields"] == ["WGS_Long"]                

def test_invalid_json():
    with app.test_client() as client:
        response = client.post(
            "/convert",
            data='{"convertID": "WGS_DD", "WGS_Lat": "-7", "WGS_Long": "110"', # missing a curly brace
            content_type="application/json"
        )

        assert response.status_code == 400

def test_unsupported_utm_dd_latitude():
    with app.test_client() as client:
        response = client.post(
            "/convert",
            json={
                "convertID": "WGS_DD",
                "WGS_Lat": "-90",
                "WGS_Long": "110"
            }
        )

        assert response.status_code == 200
        assert response.json["WGS_Lat_D"] == "-90"
        assert response.json["WGS_Long_D"] == "110"
        assert response.json["UTM_X"] is None
        assert response.json["UTM_Y"] is None
        assert len(response.json["warnings"]) > 0

def test_valid_dd():
    with app.test_client() as client:
        response = client.post(
            "/convert",
            json={
                "convertID": "WGS_DD",
                "WGS_Lat": "-7",
                "WGS_Long": "110"
            }
        )

        assert response.status_code == 200
        assert len(response.json["warnings"]) == 0

def test_unsupported_utm_dms_latitude():
    with app.test_client() as client:
        response = client.post(
            "/convert",
            json={
                "convertID": "WGS_DMS",
                "WGS_Lat_D": "-85",
                "WGS_Lat_M": "30",
                "WGS_Lat_S": "0",
                "WGS_Long_D": "110",
                "WGS_Long_M": "30",
                "WGS_Long_S": "0"
            }
        )

        assert response.status_code == 200
        assert response.json["WGS_Lat"] == -85.5
        assert response.json["WGS_Long"] == 110.5
        assert response.json["UTM_X"] is None
        assert response.json["UTM_Y"] is None
        assert len(response.json["warnings"]) > 0

def test_valid_dms():
    with app.test_client() as client:
        response = client.post(
            "/convert",
            json={
                "convertID": "WGS_DMS",
                "WGS_Lat_D": "-7",
                "WGS_Lat_M": "30",
                "WGS_Lat_S": "30.50",
                "WGS_Long_D": "110",
                "WGS_Long_M": "30",
                "WGS_Long_S": "30.50"
            }
        )

        assert response.status_code == 200
        assert len(response.json["warnings"]) == 0