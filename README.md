<!-- ChatGPT was used to generate and review the instructions and descriptions. -->
# Peta-in - Coordinate Converter
Peta-in is a web based GIS tools app that runs on Flask framework. Coordinate Converter is the first tool to be implemented in this app. It supports the WGS84 Decimal Degrees (DD), Degrees Minutes Seconds (DMS), and UTM formats.

Access [Here](https://romiidn.pythonanywhere.com/)

## Features
- Conversion between WGS84 Decimal Degrees, Degrees Minutes Seconds, and UTM.
- Bidirectional coordinate conversion.
- Interactive map powered by Leaflet.
- Coordinate selection directly from the map.
- Conversion history.
- Copy converted coordinates to clipboard.
- Dark and light themes.
- Asynchronous conversion requests without page reloads.

## Technologies

**Backend**
- Python
- Flask

**Frontend**
- HTML5
- CSS3
- JavaScript
- Leaflet

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/romiIDN/peta-in
cd peta-in
```

### 2. Create a virtual environment
```bash
python -m venv venv
```
Activate it:

Windows:
```bash
venv\Scripts\activate
```

Linux/macOS:
```bash
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the application
```bash
python app.py
```

Open your browser and visit:
http://127.0.0.1:5000

## Usage
1. Select the coordinate format you want to use on the form panel.
2. Enter your coordinates or select a location directly from the interactive map.
3. Submit the conversion by pressing **Convert** button.
4. The converted result will be displayed on the map.
5. View and copy the converted coordinates.

## Coordinate System

Peta-in uses WGS84 as its geographic reference datum and supports:

- Geographic coordinates in Decimal Degrees.
- Geographic coordinates in Degrees Minutes Seconds.
- Universal Transverse Mercator coordinates.

## Limitations

- Standard UTM zone assignment is used; special zone exceptions are not currently implemented: Southwest Norway (56°N to 64°N) and Svalbard (72°N to 84°N, Band X).
- Coordinate conversion precision is limited by the numerical precision rounding used in the implementation.

## License

MIT License
