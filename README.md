# Load Cell Test Rig

A load cell measurement system using Arduino UNO with HX711 amplifier, featuring a Streamlit web interface for calibration, testing, and data visualization.

## Features

- **Multi-point calibration** with known weights and linear regression fitting
- **Real-time force measurement** with live graphing during tests
- **Test data recording** with automatic CSV storage
- **Results visualization** with calibration conversion to kilograms
- **Data export** in raw or calibrated formats

## Hardware Requirements

| Component | Description |
|-----------|-------------|
| Arduino UNO | Microcontroller board |
| HX711 | Load cell amplifier module |
| Load cell(s) | Force sensing element |
| USB cable | Arduino to PC connection |

### Wiring

Connect the HX711 module to the Arduino UNO:

| HX711 Pin | Arduino Pin | Wire Color (reference) |
|-----------|-------------|------------------------|
| DAT (Data) | D8 | Yellow |
| CLK (Clock) | D9 | White |
| VCC | 5V | Red |
| GND | GND | Black |

## Software Installation

### Arduino Setup

1. Install the [Arduino IDE](https://www.arduino.cc/en/software)
2. Install the HX711 library:
   - Open Arduino IDE
   - Go to **Sketch > Include Library > Manage Libraries**
   - Search for "HX711" and install **HX711 by bogde**
3. Open `arduino/loadcell_reader/loadcell_reader.ino`
4. Select your board: **Tools > Board > Arduino UNO**
5. Select your port: **Tools > Port > (your Arduino port)**
6. Click **Upload**

### Python Setup

Requires Python 3.8+

```bash
pip install -r requirements.txt
```

Dependencies:
- streamlit
- pyserial
- pandas
- numpy
- plotly

## Usage

### Starting the Application

```bash
streamlit run app/Home.py
```

The web interface will open in your browser.

### Connecting the Arduino

1. Connect the Arduino UNO via USB
2. Use the sidebar port selector to choose the COM port
3. Click **Connect** to establish communication

### Calibration

1. Navigate to the **Calibration** page
2. Start a new calibration with no load on the cell (zero point)
3. Add known weights incrementally, recording readings at each step
4. The system calculates a linear calibration factor (slope) with R² fit quality

### Running Tests

1. Navigate to the **Test** page
2. Enter a unique test ID
3. Click **Start Test** to begin recording
4. Apply force to the load cell - data is recorded in real-time with live graphing
5. Click **Stop & Save** to end the test

### Viewing Results

1. Navigate to the **Results** page
2. Select tests to compare from the filter
3. View overlaid graphs showing force over time
4. Export data as CSV (raw or calibrated to kg)

## Project Structure

```
├── arduino/
│   └── loadcell_reader/
│       └── loadcell_reader.ino    # Arduino firmware
├── app/
│   ├── Home.py                    # Main Streamlit entry point
│   ├── pages/
│   │   ├── 1_Calibration.py       # Calibration interface
│   │   ├── 2_Test.py              # Test recording interface
│   │   └── 3_Results.py           # Results visualization
│   ├── utils/
│   │   ├── arduino_serial.py      # Serial communication
│   │   ├── calibration.py         # Calibration data handling
│   │   ├── pin_config.py          # UI components
│   │   ├── test_data.py           # Test data storage
│   │   └── test_runner.py         # Background test recording
│   └── data/
│       ├── calibration.csv        # Calibration data
│       └── test_results.csv       # Test results
└── requirements.txt
```

## License

MIT License

Copyright (c) 2026

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
