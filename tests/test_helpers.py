# ChatGPT was used to discuss implementation approaches and debugging.
# The final implementation was reviewed and adapted by the author.

import pytest
from pyproj import Transformer
from helpers import (
    validate_wgs_dd,
    validate_wgs_dms,
    validate_utm,
    convert_dd_to_dms,
    convert_dms_to_dd,
    convert_utm_to_wgs,
    convert_wgs_to_utm
)

transformer_wgs_to_utm49s = Transformer.from_crs("EPSG:4326", "EPSG:32749", always_xy=True)
transformer_wgs_to_utm49n = Transformer.from_crs("EPSG:4326", "EPSG:32649", always_xy=True)

def test_valid_dd():
    errors = validate_wgs_dd(-7,"110")

    assert errors == []

def test_invalid_dd():
    errors = validate_wgs_dd("-91","110")

    assert len(errors) > 0

def test_valid_dms():
    errors = validate_wgs_dms("-7",30,"30",110,"59",59)

    assert errors == []

def test_invalid_dms():
    errors = validate_wgs_dms("-7","60","30","110","59","59")

    assert len(errors) > 0

def test_valid_utm_northern():
    errors = validate_utm("300000",5000000,"49","N")

    assert errors == []

def test_valid_utm_southern():
    errors = validate_utm("300000",5000000,"49","S")

    assert errors == []

def test_invalid_utm():
    errors = validate_utm("300000","5000000","49", 2)

    assert len(errors) > 0    

def test_dd_dms():
    degrees, minutes, seconds = convert_dd_to_dms("-7.54321")

    assert degrees == "-7"
    assert minutes == 32
    assert seconds == pytest.approx(35.556, abs=0.0001)

def test_dms_dd():
    result = convert_dms_to_dd("-7", "32", "35.556")

    assert result == pytest.approx(-7.54321, abs=0.0000001)

def test_utm_northern_roundtrip():
    input_lat = 7.54321
    input_long = 110.09876

    x, y, zone, hemisphere = convert_wgs_to_utm(input_lat, input_long)

    result_lat, result_long = convert_utm_to_wgs(x, y, zone, hemisphere)

    assert hemisphere == "N"
    assert result_lat == pytest.approx(input_lat, abs=0.00001)
    assert result_long == pytest.approx(input_long, abs=0.00001)

def test_utm_southern_roundtrip():
    input_lat = -7.54321
    input_long = 110.09876

    x, y, zone, hemisphere = convert_wgs_to_utm(input_lat, input_long)

    result_lat, result_long = convert_utm_to_wgs(x, y, zone, hemisphere)

    assert hemisphere == "S"
    assert result_lat == pytest.approx(input_lat, abs=0.00001)
    assert result_long == pytest.approx(input_long, abs=0.00001)

def test_utm_southern_pyproj():
    lat = -7.54321
    long = 110.09876

    x_ori, y_ori, zone_ori, hemisphere_ori = convert_wgs_to_utm(lat, long)
    x_pyproj, y_pyproj = transformer_wgs_to_utm49s.transform(long, lat)

    lat_ori, long_ori = convert_utm_to_wgs(x_ori, y_ori, zone_ori, hemisphere_ori)
    long_pyproj, lat_pyproj = transformer_wgs_to_utm49s.transform(x_ori, y_ori, direction="INVERSE")

    assert zone_ori == 49
    assert hemisphere_ori == "S"
    assert x_ori == pytest.approx(x_pyproj, abs=0.01)
    assert y_ori == pytest.approx(y_pyproj, abs=0.01)
    assert lat_ori == pytest.approx(lat_pyproj, abs=0.00001)
    assert long_ori == pytest.approx(long_pyproj, abs=0.00001)
    assert lat_ori == pytest.approx(lat, abs=0.00001)
    assert long_ori == pytest.approx(long, abs=0.00001)

def test_utm_northern_pyproj():
    lat = 7.54321
    long = 110.09876

    x_ori, y_ori, zone_ori, hemisphere_ori = convert_wgs_to_utm(lat, long)
    x_pyproj, y_pyproj = transformer_wgs_to_utm49n.transform(long, lat)

    lat_ori, long_ori = convert_utm_to_wgs(x_ori, y_ori, zone_ori, hemisphere_ori)
    long_pyproj, lat_pyproj = transformer_wgs_to_utm49n.transform(x_ori, y_ori, direction="INVERSE")

    assert zone_ori == 49
    assert hemisphere_ori == "N"
    assert x_ori == pytest.approx(x_pyproj, abs=0.01)
    assert y_ori == pytest.approx(y_pyproj, abs=0.01)
    assert lat_ori == pytest.approx(lat_pyproj, abs=0.00001)
    assert long_ori == pytest.approx(long_pyproj, abs=0.00001)
    assert lat_ori == pytest.approx(lat, abs=0.00001)
    assert long_ori == pytest.approx(long, abs=0.00001)