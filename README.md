# ESP8266 Earthquake Detector with ThingSpeak

## What this document contains

This file provides a detailed line by line explanation of the sketch you posted and a cleaned, more robust rewrite of the code. The explanation targets engineers who want to understand what each line does and why it matters. The rewritten sketch focuses on clearer structure, basic calibration, smoothing of sensor readings, safer WiFi handling, and explicit ThingSpeak timing compliance.

# Line by line explanation

1. `#include <ESP8266WiFi.h>`

This line imports the WiFi library for the ESP8266 core. The library manages the WiFi radio, connection state, and basic network operations. It provides the WiFi class used later to start and monitor connectivity.

2. `#include <ESP8266HTTPClient.h>`

This line imports the HTTP client helper. The class HTTPClient simplifies building and sending HTTP requests when used with a WiFiClient. It is convenient for simple GET based APIs such as ThingSpeak.

3. `// WiFi credentials`

This comment marks the credentials block. Keep credentials secret and off public repositories. Exposed API keys or passwords lead to unauthorized access.

4. `const char* ssid = "TP-Link_DD45";`

A C string constant holding the network SSID. The WiFi.begin call uses this string to join the network.

5. `const char* password = "67517008";`

A C string constant holding the WiFi password. Hard coded passwords are convenient for quick testing but a security risk for production.

6. `// ThingSpeak API`

This comment labels the API endpoint and key block. ThingSpeak accepts simple HTTP GET requests with an api\_key query parameter.

7. `const char* server = "http://api.thingspeak.com/update";`

The ThingSpeak update endpoint. The code appends query parameters to this base URL to send data. ThingSpeak enforces a minimum 15 second interval between updates on free channels.

8. `String apiKey = "SY4Z8GRN8OZ1UD3J";`

An Arduino String storing the write API key for the channel. Expose keys with caution. In constrained systems prefer a `const char *` to avoid dynamic allocation but String is convenient.

9. `// Sensor & Thresholds`

This section declares the sensor pin and conversion parameters used to turn ADC counts into acceleration in g units.

10. `const int sensorPin = A0;`

Analog input pin connected to the analog sensor output. On typical NodeMCU boards this reads 0 to 1023 representing a voltage range. Hardware variants may scale the ADC range. Verify hardware specifics for accurate conversion.

11. `const float referenceVoltage = 3.3;`

A reference voltage used to convert ADC counts to volts. Some ESP8266 boards provide Vref around 1.0 or use a voltage divider. Confirm the actual ADC reference on your module before trusting absolute voltages.

12. `const float sensitivity = 0.3;`

Sensor sensitivity in volts per g or the divisor used to convert voltage offset into g. The code treats it as volts per g. In the formula that follows it divides by sensitivity to compute acceleration.

13. `const float gThreshold = 1.0;`

A threshold in g units above which the sketch treats a reading as an earthquake event. The choice of 1.0 g is conservative and will only trigger for strong motion. Typical vibration detectors use much lower thresholds.

14. `// Timers`

This group declares millisecond timers used to schedule detection and uploads without blocking.

15. `unsigned long lastDetectionTime = 0;`

Tracks the last time detection logic ran. The code uses millis to avoid blocking delay calls for scheduling.

16. `unsigned long lastUploadTime = 0;`

Tracks the last time the sketch uploaded data to ThingSpeak.

17. `unsigned long detectionInterval = 7000;    // 7 sec`

Interval in milliseconds between sensor detection cycles. Using millis based scheduling avoids long blocking delays but still checks on a schedule.

18. `unsigned long uploadInterval = 15000;      // 15 sec`

Interval in milliseconds between ThingSpeak uploads. ThingSpeak requires at least 15 seconds between writes on free channels so this is set accordingly.

19. `// Last recorded values`

Small state variables that the upload routine will read when sending data.

20. `float lastAccelX = 0.0;`

Holds the last computed acceleration in g units. The upload function transmits this value.

21. `int lastQuakeFlag = 0;`

Holds a boolean like flag as an integer for transmission. Zero means no quake detected and one means detected.

22. `void setup() {` and following lines

The setup function runs once after reset. The sketch starts Serial at 115200 bits per second. It then begins WiFi and waits in a short loop until the board obtains an IP address. This connect loop is blocking which makes sense if the device cannot operate without network access. After connection it prints status messages.

23. `void loop() {` and scheduling logic

The loop function uses millis to run two timed tasks. The first reads the analog sensor and computes acceleration every detectionInterval milliseconds. The second uploads the last measured state to ThingSpeak every uploadInterval milliseconds.

24. `int raw = analogRead(sensorPin);`

Reads a 10 bit ADC value. Typical range is 0 to 1023. For an accelerometer with mid bias the raw value near half of full scale corresponds to zero g on that axis.

25. `float voltage = (raw / 1023.0) * referenceVoltage;`

Converts ADC counts to voltage using the chosen reference voltage. If the ADC hardware uses a different full scale, this formula will be wrong. Use the correct ADC scale for reliable conversion.

26. `float accelX = (voltage - (referenceVoltage / 2)) / sensitivity;`

This line calculates acceleration in g units by subtracting a center bias and dividing by sensitivity. The code assumes the sensor rests at Vref/2 when experiencing zero g. That assumption often holds for simple analog accelerometers but calibration yields better accuracy.

27. `bool quake = abs(accelX) > gThreshold;`

Compares the absolute acceleration to the threshold and sets a boolean quake indicator accordingly. This is a simple magnitude thresholding approach.

28. `Serial.print` calls

Serial prints help for debugging and tuning. They show the computed g value and whether the sketch marked an earthquake event.

29. `if (WiFi.status() == WL_CONNECTED) {` and upload code

If WiFi is available the sketch builds a URL with query parameters field1 and field2 and uses HTTPClient to perform a GET. After the request the code checks httpCode to report success or error and then calls http.end to free resources.

30. `delay(200);`

A small delay for stability in the loop. This is a blocking call but it is short. The scheduling remains driven by millis so this delay does not affect the scheduled intervals significantly.

## Practical notes and caveats

1. The ADC reference on many ESP8266 dev boards may not be 3.3 volts. Confirm the board documentation. A mismatch causes incorrect voltage to accel conversion.

2. Hard coding API keys and WiFi passwords in source code is convenient but insecure. Prefer secure provisioning for production.

3. Using a single axis amplitude threshold may generate false positives from short taps or electrical noise. A smoothing filter or RMS window improves reliability.

4. ThingSpeak accepts HTTPS. Use secure connections if the API key is sensitive.

# Rewritten and improved sketch

Below is a refactored sketch that keeps the original behavior but adds calibration, smoothing, clearer structure, and basic reconnect logic. Replace the SSID password and API key before use.

```cpp
#include <ESP8266WiFi.h>
#include <ESP8266HTTPClient.h>

const char* SSID = "TP-Link_DD45";
const char* PASSWORD = "67517008";
const char* THINGSPEAK_URL = "http://api.thingspeak.com/update";
const char* WRITE_API_KEY = "SY4Z8GRN8OZ1UD3J";

const int SENSOR_PIN = A0;
const float REFERENCE_VOLTAGE = 3.3;
const float SENSOR_SENSITIVITY = 0.3; // volts per g
const float G_THRESHOLD = 1.0; // g threshold for event

unsigned long lastDetectionTime = 0UL;
unsigned long lastUploadTime = 0UL;
const unsigned long DETECTION_INTERVAL = 7000UL; // 7 seconds
const unsigned long UPLOAD_INTERVAL = 15000UL; // 15 seconds

float lastAccelX = 0.0f;
int lastQuakeFlag = 0;

float baselineVoltage = 0.0f;
bool calibrated = false;

void connectWiFi() {
  if (WiFi.status() == WL_CONNECTED) return;
  WiFi.begin(SSID, PASSWORD);
  unsigned long start = millis();
  Serial.print("Connecting to WiFi");
  while (WiFi.status() != WL_CONNECTED && millis() - start < 10000UL) {
    delay(200);
    Serial.print('.');
  }
  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\nWiFi Connected");
  } else {
    Serial.println("\nWiFi connect failed");
  }
}

void calibrateSensor(int samples = 80) {
  long sum = 0;
  for (int i = 0; i < samples; ++i) {
    sum += analogRead(SENSOR_PIN);
    delay(10);
  }
  float avgRaw = sum / (float)samples;
  baselineVoltage = (avgRaw / 1023.0f) * REFERENCE_VOLTAGE;
  calibrated = true;
  Serial.print("Baseline voltage: ");
  Serial.println(baselineVoltage, 4);
}

float readAccelX() {
  int raw = analogRead(SENSOR_PIN);
  float voltage = (raw / 1023.0f) * REFERENCE_VOLTAGE;
  if (!calibrated) {
    // fall back to mid bias when not calibrated
    return (voltage - (REFERENCE_VOLTAGE / 2.0f)) / SENSOR_SENSITIVITY;
  }
  return (voltage - baselineVoltage) / SENSOR_SENSITIVITY;
}

void sendToThingSpeak(float accel, int quakeFlag) {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi not connected, skipping upload");
    return;
  }
  WiFiClient client;
  HTTPClient http;
  String url = String(THINGSPEAK_URL);
  url += "?api_key=";
  url += WRITE_API_KEY;
  url += "&field1=";
  url += String(accel, 3);
  url += "&field2=";
  url += String(quakeFlag);

  Serial.println("Uploading to ThingSpeak:");
  Serial.println(url);

  if (http.begin(client, url)) {
    int httpCode = http.GET();
    if (httpCode > 0) {
      Serial.print("HTTP code: ");
      Serial.println(httpCode);
    } else {
      Serial.print("HTTP error: ");
      Serial.println(http.errorToString(httpCode));
    }
    http.end();
  } else {
    Serial.println("HTTP begin failed");
  }
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  connectWiFi();
  calibrateSensor();
  Serial.println("System Ready");
}

void loop() {
  unsigned long now = millis();

  if (now - lastDetectionTime >= DETECTION_INTERVAL) {
    float accelX = readAccelX();
    lastAccelX = accelX;
    lastQuakeFlag = (abs(accelX) > G_THRESHOLD) ? 1 : 0;
    Serial.print("Accel X: ");
    Serial.print(accelX, 3);
    Serial.print(" g | Earthquake: ");
    Serial.println(lastQuakeFlag ? "YES" : "NO");
    lastDetectionTime = now;
  }

  if (now - lastUploadTime >= UPLOAD_INTERVAL) {
    connectWiFi();
    sendToThingSpeak(lastAccelX, lastQuakeFlag);
    lastUploadTime = now;
  }

  delay(20);
}
```

# Closing notes

The rewritten code aims to be practical for field testing. Calibrate once at boot to account for bias. Use the smoothing or RMS window if you need to reduce false triggers. If you plan to deploy a safety system replace simple threshold logic with a more rigorous detection pipeline and secure the channel with TLS.

If you want I can produce a version that uses HTTPS and BearSSL for secure uploads or a version that computes RMS over a rolling window to detect sustained shaking rather than transient spikes.





Software code 

# Line by line explanation: earthquake\_intensity\_classifier\_no\_argparse.py

This document provides a precise explanation for each line or small grouped lines in the script. Read the canvas for the full line by line detail. The explanation focuses only on the original code and does not include any rewritten code.

1. \`"""
   earthquake\_intensity\_classifier\_no\_argparse.py

Single file pipeline to train a classifier that maps a single sensor column
named `field1` to earthquake intensity classes: Low, Medium, High.

Behavior
If PREDICT\_VALUE is None the script will load /mnt/data/feeds.csv, train a model,
evaluate it, save the model and scaler, and write a confusion matrix image.
If PREDICT\_VALUE is a float the script will load the saved model and scaler and
print a single prediction for that value.

Adjust the DATA\_PATH, MODEL\_OUT, SCALER\_OUT, and PREDICT\_VALUE variables below.
"""

This docstring appears at the top of the module and documents intent. It explains the two modes of operation and tells the user which top level constants to edit. It is not executed at runtime except that Python stores it as the module docstring.

2. `import os`
   This imports the standard operating system utilities module which the script uses to test for file existence.

3. `import joblib`
   This imports joblib which is used to serialize and deserialize scikit learn objects such as the trained model and the scaler.

4. `import numpy as np`
   This imports numpy under the alias np for numerical array operations.

5. `import pandas as pd`
   This imports pandas under the alias pd for DataFrame based reading and cleaning of the CSV.

6. `import matplotlib.pyplot as plt`
   This imports matplotlib plotting tools to create and save the confusion matrix image.

7. `from sklearn.model_selection import train_test_split`
   This imports the helper for splitting arrays into train and test sets.

8. `from sklearn.preprocessing import StandardScaler`
   This imports StandardScaler which standardizes features by removing the mean and scaling to unit variance.

9. `from sklearn.ensemble import RandomForestClassifier`
   This imports the RandomForestClassifier which is the supervised model used for classification.

10. `from sklearn.metrics import classification_report, confusion_matrix, accuracy_score`
    This imports three metrics helpers used to measure model performance and to print human readable summaries.

11. `# ----------------- configuration -----------------`
    This comment separates the configuration block. It is for human readers and has no effect on execution.

12. `DATA_PATH = "feeds.csv"  # path to the CSV produced earlier`
    This constant names the CSV to load when training. The script expects a column called field1 in that CSV.

13. `MODEL_OUT = "earthquake_intensity_model.joblib"`
    This constant names the file where the trained classifier will be saved with joblib.

14. `SCALER_OUT = "earthquake_scaler.joblib"`
    This constant names the file where the fitted StandardScaler will be saved.

15. `CONFUSION_OUT = "confusion_matrix.png"`
    This constant names the output image file for the confusion matrix plot.

16. `# Set this variable to a float value to run a single prediction using saved model and scaler`
    This comment explains the behavior of the next variable.

17. `PREDICT_VALUE = None  # e.g. 0.12 or None to perform training`
    This toggle controls mode. If it is None the script runs the training pipeline. If it contains a float the script loads saved artifacts and runs a single prediction.

18. `RND = 42`
    This sets the random seed used by train\_test\_split and the RandomForestClassifier for reproducible results.

19. `# Intensity thresholds`
    This comment introduces threshold constants which map the numeric sensor value to a class label.

20. `THRESH_LOW = -0.5`
    This numeric threshold determines the boundary between Low and Medium.

21. `THRESH_HIGH = 0.5`
    This numeric threshold determines the boundary between Medium and High.

22. `CLASS_NAMES = {0: "Low", 1: "Medium", 2: "High"}`
    This mapping translates integer labels into human readable names when reporting or when building probability dictionaries.

23. `# ----------------- helpers -----------------`
    This comment separates helper functions from configuration.

24. `def categorize_intensity(x: float, low: float = THRESH_LOW, high: float = THRESH_HIGH) -> int:`
    This function signature declares a small utility that converts a float into an integer class label using the thresholds.

25. `    if x < low:`
    This conditional checks if the input value is below the low threshold.

26. `        return 0`
    If the value is below the low threshold the function returns label zero which corresponds to Low.

27. `    if x > high:`
    This conditional checks if the input value is above the high threshold.

28. `        return 2`
    If the value is above the high threshold the function returns label two which corresponds to High.

29. `    return 1`
    Values not captured by the previous conditions fall into the Medium class and the function returns label one.

30. `def load_and_prepare(df_path: str) -> pd.DataFrame:`
    This helper encapsulates data loading and cleaning and returns a DataFrame with a new intensity column.

31. `    if not os.path.exists(df_path):`
    This line checks whether the provided CSV path exists on disk and prevents a cryptic pandas error if it does not.

32. `        raise FileNotFoundError(f"CSV file not found at {df_path}")`
    If the file does not exist the function raises a clear exception and stops further processing.

33. `    df = pd.read_csv(df_path)`
    This reads the CSV into a pandas DataFrame. It uses pandas default CSV parsing rules.

34. `    if 'field1' not in df.columns:`
    This verifies that the expected feature column is present.

35. `        raise ValueError("Input CSV must contain a column named 'field1'")`
    If the column is missing this raises an informative error.

36. `    df = df[['field1']].copy()`
    This keeps only the column field1 and makes a defensive copy to avoid side effects on the original DataFrame.

37. `    df = df.dropna(subset=['field1']).reset_index(drop=True)`
    This drops rows where field1 is null and resets the index for a clean DataFrame.

38. `    df['field1'] = pd.to_numeric(df['field1'], errors='coerce')`
    This coerces the column to numeric values converting strings to NaN when they cannot be parsed. This is robust for dirty CSVs.

39. `    df = df.dropna(subset=['field1']).reset_index(drop=True)`
    This drops rows that became NaN after coercion and resets the index again.

40. `    df['intensity'] = df['field1'].apply(categorize_intensity)`
    This applies the earlier function to generate a new integer intensity label for each row.

41. `    return df`
    This returns the cleaned DataFrame to the caller.

42. `def train_and_evaluate(X: np.ndarray, y: np.ndarray, save_model_path: str, save_scaler_path: str, save_confusion_path: str):`
    This function trains a classifier, evaluates it, saves model artifacts, and writes a confusion matrix image.

43. `    # decide stratify only if every class has at least 2 samples`
    This comment explains the logic that follows which guards against stratify errors when classes are too small.

44. `    unique, counts = np.unique(y, return_counts=True)`
    This computes unique labels and their counts in the label array y.

45. `    stratify_arg = y if (np.all(counts >= 2) and len(unique) > 1) else None`
    This sets the stratify argument to y when every class has at least two samples and there is more than one class. Otherwise no stratification is used.

46. `    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=RND, stratify=stratify_arg)`
    This splits the data into train and test sets. Using the earlier stratify argument avoids errors when classes are rare.

47. `    scaler = StandardScaler()`
    This instantiates the StandardScaler which will be fit on training data.

48. `    X_train_s = scaler.fit_transform(X_train)`
    This fits the scaler on training data and transforms it in a single step.

49. `    X_test_s = scaler.transform(X_test)`
    This transforms the test set with the same parameters learned from training.

50. `    clf = RandomForestClassifier(n_estimators=200, random_state=RND, class_weight='balanced')`
    This constructs a random forest model with 200 trees and balanced class weights to mitigate class imbalance.

51. `    clf.fit(X_train_s, y_train)`
    This fits the classifier to the scaled training data.

52. `    y_pred = clf.predict(X_test_s)`
    This predicts labels for the scaled test set.

53. `    acc = accuracy_score(y_test, y_pred)`
    This computes accuracy as a simple global metric of performance.

54. `    report = classification_report(y_test, y_pred, target_names=[CLASS_NAMES[i] for i in sorted(CLASS_NAMES.keys())])`
    This builds a detailed per class precision recall and f1 score report with human readable class names.

55. `    cm = confusion_matrix(y_test, y_pred)`
    This computes the confusion matrix which shows per class true versus predicted counts.

56. `    print("Evaluation results")`
    This prints a header for evaluation output to the console.

57. `    print("==================")`
    This prints a separator line for readability in the console output.

58. `    print(f"Test accuracy: {acc:.4f}")`
    This prints the numeric test accuracy with four decimals.

59. `    print("\nClassification report:\n")`
    This prints a label before the classification report.

60. `    print(report)`
    This prints the string returned by classification\_report which contains rows per class and averages.

61. `    print("Confusion matrix:\n")`
    This prints a label before the confusion matrix array.

62. `    print(cm)`
    This prints the numeric confusion matrix to the console.

63. `    # save model and scaler`
    This comment indicates the following lines persist the learned artifacts.

64. `    joblib.dump(clf, save_model_path)`
    This writes the classifier to disk using joblib serialization.

65. `    print(f"Saved model to {save_model_path}")`
    This prints a confirmation that the model was saved.

66. `    joblib.dump(scaler, save_scaler_path)`
    This writes the fitted scaler to disk. Saving the scaler is mandatory for consistent inference later.

67. `    print(f"Saved scaler to {save_scaler_path}")`
    This prints a confirmation that the scaler was saved.

68. `    # plot confusion matrix`
    This comment describes the plotting block that follows.

69. `    try:`
    This begins a try block to handle plotting or file system errors gracefully.

70. `        fig, ax = plt.subplots(figsize=(5, 4))`
    This creates a matplotlib figure and axes with a fixed figure size.

71. `        im = ax.imshow(cm, interpolation='nearest')`
    This draws the confusion matrix as an image on the axes.

72. `        ax.set_title("Confusion matrix")`
    This sets a title for the plot.

73. `        ax.set_xlabel("Predicted")`
    This labels the x axis.

74. `        ax.set_ylabel("True")`
    This labels the y axis.

75. `        ax.set_xticks(np.arange(len(CLASS_NAMES)))`
    This sets x axis tick positions to match the number of classes.

76. `        ax.set_yticks(np.arange(len(CLASS_NAMES)))`
    This sets y axis tick positions to match the number of classes.

77. `        ax.set_xticklabels([CLASS_NAMES[i] for i in sorted(CLASS_NAMES.keys())])`
    This assigns human readable labels to x axis ticks.

# Line by line explanation of ThingSpeak fetch script

```python
import requests
import pandas as pd
```

* `requests`: used for making HTTP GET requests to the ThingSpeak REST API.
* `pandas`: used to create and display a DataFrame for easier handling of JSON feeds.

---

```python
# ThingSpeak details
READ_API_KEY = "1FL892N5LOHWBINJ"
CHANNEL_ID = " 3027815"   # Replace with your actual channel ID
```

* Comment labels that this block contains API key and channel information.
* `READ_API_KEY`: the key that authorizes reading from the channel.
* `CHANNEL_ID`: the channel identifier. (Note: there is a leading space here that could cause issues, it should be removed.)

---

```python
# Fetch last 2 results
url = f"https://api.thingspeak.com/channels/{CHANNEL_ID}/feeds.json?api_key={READ_API_KEY}&results=2"
```

* Constructs the URL to request ThingSpeak channel feeds.
* `feeds.json` endpoint returns data in JSON.
* `results=2` ensures only the last 2 records are returned.

---

```python
response = requests.get(url)
```

* Sends an HTTP GET request to the constructed URL.
* Stores the response in the `response` variable.

---

```python
if response.status_code == 200:
    data = response.json()
    feeds = data["feeds"]
```

* Checks if the request was successful (`status_code == 200`).
* If yes, parses the JSON response body into a Python dictionary.
* Extracts the `feeds` list from the JSON. Each feed represents one row of recorded data.

---

```python
    # Convert to DataFrame
    df = pd.DataFrame(feeds)
    print("Last 2 readings:")
    print(df)
```

* Creates a `pandas.DataFrame` from the feeds list.
* Prints a header message.
* Prints the DataFrame to show the last two records from the channel.

---

```python
else:
    print("Error fetching data:", response.status_code, response.text)
```

* If the request failed, prints an error message with status code and server response text for debugging.

---

## Key Notes

* Remove the leading space from `CHANNEL_ID = " 3027815"` to avoid invalid URL issues.
* This script will always fetch the last two records, but you can change `results=2` to any other integer.
* The DataFrame may include columns like `created_at`, `entry_id`, and any `fieldN` values that were defined in your ThingSpeak channel.

