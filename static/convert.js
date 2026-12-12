// ChatGPT was used to discuss overall implementation approaches and debugging.
// Cursor was used to fix some of the input validation code.
// DeepSeek generated web was used as a reference to implement some of the web features (e.g, conversion history, result copy to clipboard and recenter buttons, toast).
// The final implementation was reviewed and adapted by the author.

document.addEventListener('DOMContentLoaded', () => {
    const osm = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    });

    const alidadeSmoothDark = L.tileLayer("https://tiles.stadiamaps.com/tiles/alidade_smooth_dark/{z}/{x}/{y}{r}.png", {
        maxZoom: 20,
        attribution: '&copy; <a href="https://stadiamaps.com/attribution/" target="_blank">Stadia Maps</a> &copy; <a href="https://openmaptiles.org/" target="_blank">OpenMapTiles</a> &copy; <a href="https://www.openstreetmap.org/copyright" target="_blank">OpenStreetMap</a>'
    });

    const baseMaps = {
        "OpenStreetMap": osm,
        "Dark Mode": alidadeSmoothDark
    };

    const map = L.map("map", {
        center: [-4.541366, 120.217909],
        zoom: 4,
        layers: (document.documentElement.dataset.theme === "dark" ? [alidadeSmoothDark] : [osm])
    });

    L.control.layers(baseMaps).addTo(map);

    const formWGS_DD = document.querySelector("#formWGS_DD");
    const WGS_Lat = formWGS_DD.elements.namedItem("WGS_Lat");
    const WGS_Long = formWGS_DD.elements.namedItem("WGS_Long");
    const toast = document.getElementById("toast");
    const toastIcon = document.getElementById("toastIcon");
    const toastMsg = document.getElementById("toastMsg");

    const forms = document.querySelectorAll("form");

    const resultCard = document.getElementById("resultCard");
    const resultDD = document.getElementById("resultDD");
    const resultDMS = document.getElementById("resultDMS");
    const resultUTM = document.getElementById("resultUTM");
    const resultCopy = document.getElementById("resultCopy");
    const resultRecenter = document.getElementById("resultRecenter");

    const historyList = document.getElementById("historyList");
    const historyEmpty = document.getElementById("historyEmpty");

    //Coordinates extraction from map
    let marker = null;
    let convertController = null; // initialize signal controller

    map.on("click", (event) => {
        const lat = event.latlng.lat;
        const lon = normalizeLongitude(event.latlng.lng); // Normalize longitude number from Leaflet into valid range of longitude.

        WGS_Lat.value = lat.toFixed(8);
        WGS_Long.value = lon.toFixed(8);

        if (marker) {
            marker.setLatLng(event.latlng);
        } else {
            marker = L.marker(event.latlng).addTo(map);
        }

        formWGS_DD.requestSubmit();
    });

    // Empties forms and marker every time pageshow occurs
    window.addEventListener("pageshow", () => {
        forms.forEach(form => {
            form.reset();
        });
        if (marker) {
            map.removeLayer(marker);
            marker = null;
        }
    });

    // Conversion
    for (const form of forms) {
        form.addEventListener("submit", async (event) => {
            event.preventDefault(); // prevent page reload

            let invalidTimer;
            if (!validateForm(form)) {
                const invalidInput = form.querySelector(":invalid"); // select the corresponding input where the validation message from
                invalidInput.classList.add("invalid");
                showToast(invalidInput.validationMessage, "warning");
                invalidTimer = setTimeout(() => {
                    invalidInput.classList.remove("invalid");
                }, 150);
                return;
            }

            convertController?.abort(); // abort previous request if convertController not null
            convertController = new AbortController(); // add AbortController to prevent racing conversion request condition

            const coordinates = Object.fromEntries(new FormData(form).entries()); // Making an object of form entries

            try {
                const convertResponse = await requestConversion(coordinates, convertController.signal);
                const result = await convertResponse.json();

                if (!convertResponse.ok) {
                    throw new Error(result.error);
                }
                const resultWarnings = result["warnings"];
                if (resultWarnings.length > 0) { // Display wanings if exists in successful request response
                    console.warn(resultWarnings);
                    showToast(resultWarnings, "warning");
                }
                delete result["warnings"];
                fillResult(result);
                if (event.submitter) {
                    if (marker) {
                        marker.setLatLng([WGS_Lat.value, WGS_Long.value]);
                    } else {
                        marker = L.marker([WGS_Lat.value, WGS_Long.value]).addTo(map);
                    }
                    map.setView(marker.getLatLng(), 7);
                    renderResult(coordinates, result);
                    addHistory(coordinates, result);
                    if (resultWarnings.length === 0) showToast("Conversion successful", "success");
                } else { // Assumes that the coordinates were selected from the map
                    map.setView(marker.getLatLng());
                    coordinates["convertID"] = "Map_DD";
                    renderResult(coordinates, result);
                    addHistory(coordinates, result);
                }
            } catch (error) {
                if (error.name === "AbortError") {
                    return;
                }
                console.error(error.message);
                showToast(error.message.replace(/,/g, "\n"), "error");
            }
        });
    }

    
    // Results features
    resultCopy.addEventListener('click', async () => {
        const text = `${resultDD.textContent}\n${resultDMS.textContent}\n${resultUTM.textContent}`;
        try {
            await navigator.clipboard.writeText(text);
            showToast("Copied to clipboard", "info");
        } catch {
            showToast("Copy failed - Select manually", "error");
        }
    });

    resultRecenter.addEventListener(`click`, () => {
        if (marker) {
            map.flyTo(marker.getLatLng(), 7, {duration: 0.5});
        }
    })

    function renderResult(input, result) {
        const record = {
            ...input,
            ...result
        };
        resultDD.textContent = hasValues(record, ["WGS_Lat","WGS_Long"])
        ? `${record["WGS_Lat"]}°, ${record["WGS_Long"]}°` : "-";
        resultDMS.textContent = hasValues(record, ["WGS_Lat_D","WGS_Lat_M","WGS_Lat_S","WGS_Long_D", "WGS_Long_M", "WGS_Long_S"])
        ? `${record["WGS_Lat_D"]}°${record["WGS_Lat_M"]}'${record["WGS_Lat_S"]}", ${record["WGS_Long_D"]}°${record["WGS_Long_M"]}'${record["WGS_Long_S"]}"` : "-";
        resultUTM.textContent = hasValues(record, ["UTM_X", "UTM_Y", "UTM_Zone", "UTM_hemisphere"])
        ? `${record["UTM_X"]}m, ${record["UTM_Y"]}m, Zone ${record["UTM_Zone"]}${record["UTM_hemisphere"]}` : "-";
        resultCard.hidden = false;
    }

    // Conversion history
    function addHistory(input, result) {
        const record = {
            ...input,
            ...result,
        };
        delete record["convertID"];
        const convertID = input["convertID"]
        const li = document.createElement("li");
        const label = document.createElement("span");
        const coordinates = document.createElement("span");
        switch (convertID) {
            case "WGS_DD":
                label.textContent = convertID;
                coordinates.textContent = `${input["WGS_Lat"]}°, ${input["WGS_Long"]}°`;
                break;
            case "WGS_DMS":
                label.textContent = convertID;
                coordinates.textContent = `${input["WGS_Lat_D"]}°${input["WGS_Lat_M"]}'${input["WGS_Lat_S"]}", ${input["WGS_Long_D"]}°${input["WGS_Long_M"]}'${input["WGS_Long_S"]}"`;
                break;
            case "UTM":
                label.textContent = convertID;
                coordinates.textContent = `${input["UTM_X"]}m, ${input["UTM_Y"]}m, Zone ${input["UTM_Zone"]}${input["UTM_hemisphere"]}`;
                break;
            case "Map_DD":
                label.textContent = convertID;
                coordinates.textContent = `${input["WGS_Lat"]}°, ${input["WGS_Long"]}°`;
                break;
            default:
                label.textContent = "Unidentified convertID";
        }
        li.append(label, coordinates);
        li.addEventListener('click', () => {
            fillResult(record);
            if (marker) {
                marker.setLatLng([record["WGS_Lat"], record["WGS_Long"]]);
            } else {
                marker = L.marker([record["WGS_Lat"], record["WGS_Long"]]).addTo(map);
            }
            map.setView(marker.getLatLng(), 7);
            renderResult(input, result);
        });

        if(historyEmpty) historyEmpty.remove();
        historyList.prepend(li);
        while (historyList.children.length > 6) {
            historyList.lastElementChild.remove();
        }

    }

    let toastTimer;
    function showToast(msg, type = "success") {
        const icons ={
            success:
            `<svg class="symbol" version="1.1" viewBox="0 0 135.47 135.47" xmlns="http://www.w3.org/2000/svg"><path class="symbol-shape" d="m67.733-2.5e-6c-37.337 0-67.733 30.397-67.733 67.734 0 37.337 30.396 67.732 67.733 67.732 37.337 0 67.734-30.395 67.734-67.732 0-37.337-30.397-67.734-67.734-67.734zm0 12c30.852 0 55.734 24.882 55.734 55.734 0 30.852-24.882 55.733-55.734 55.733s-55.732-24.881-55.732-55.733c0-30.852 24.881-55.734 55.732-55.734zm32.494 29.199a6 6 0 0 0-4.254 1.7322l-37.332 36.902-19.149-18.925a6 6 0 0 0-8.4842 0.0486 6 6 0 0 0 0.049 8.4842l23.366 23.096a6.0006 6.0006 0 0 0 8.4351 0l41.553-41.072a6 6 0 0 0 0.049-8.4848 6 6 0 0 0-4.2323-1.7808z"/></svg>`,
            error:
            `<svg class="symbol" version="1.1" viewBox="0 0 135.47 135.47" xmlns="http://www.w3.org/2000/svg"><path class="symbol-shape" d="m67.734 2.5e-6c-37.337 0-67.734 30.395-67.734 67.732 0 37.337 30.397 67.734 67.734 67.734 37.337 0 67.732-30.397 67.732-67.734 0-37.337-30.395-67.732-67.732-67.732zm0 12c30.852 0 55.732 24.881 55.732 55.733 0 30.852-24.88 55.735-55.732 55.735-30.852 0-55.735-24.883-55.735-55.735 0-30.852 24.883-55.733 55.735-55.733zm-20.537 29.198a6 6 0 0 0-4.2421 1.7575 6 6 0 0 0 0 8.4842l16.293 16.294-16.293 16.293a6 6 0 0 0 0 8.4863 6 6 0 0 0 8.4842 0l16.294-16.294 16.294 16.294a6 6 0 0 0 8.4848 0 6 6 0 0 0 0-8.4863l-16.294-16.293 16.294-16.294a6 6 0 0 0 0-8.4842 6 6 0 0 0-4.2422-1.7575 6 6 0 0 0-4.2426 1.7575l-16.294 16.293-16.294-16.293a6 6 0 0 0-4.2421-1.7575z"/></svg>`,
            warning:
            `<svg class="symbol" version="1.1" viewBox="0 0 135.47 135.47" xmlns="http://www.w3.org/2000/svg"><path class="symbol-shape" d="m67.733-2.5e-6c-37.337 0-67.732 30.397-67.732 67.734 0 37.337 30.395 67.732 67.732 67.732 37.337 0 67.732-30.395 67.732-67.732 0-37.337-30.395-67.734-67.732-67.734zm0 12c30.852 0 55.732 24.882 55.732 55.734 0 30.852-24.881 55.733-55.732 55.733-30.852 0-55.732-24.881-55.732-55.733 0-30.852 24.881-55.734 55.732-55.734zm0 29.201a5.9999 5.9999 0 0 0-6.0001 6.0002v25.367a5.9999 5.9999 0 0 0 6.0001 5.9996 5.9999 5.9999 0 0 0 6.0002-5.9996v-25.367a5.9999 5.9999 0 0 0-6.0002-6.0002zm0 41.067a5.9999 5.9999 0 0 0-6.0001 5.9996 5.9999 5.9999 0 0 0 6.0001 6.0002 5.9999 5.9999 0 0 0 6.0002-6.0002 5.9999 5.9999 0 0 0-6.0002-5.9996z"/></svg>`,
            info:
            `<svg class="symbol" version="1.1" viewBox="0 0 135.47 135.47" xmlns="http://www.w3.org/2000/svg"><path class="symbol-shape" d="m67.733-2.5e-6c-37.337 0-67.732 30.395-67.732 67.732 0 37.337 30.395 67.734 67.732 67.734 37.337 0 67.732-30.397 67.732-67.734 0-37.337-30.395-67.732-67.732-67.732zm0 12c30.852 0 55.732 24.88 55.732 55.732 0 30.852-24.881 55.735-55.732 55.735-30.852 0-55.732-24.883-55.732-55.735 0-30.852 24.881-55.732 55.732-55.732zm0 29.199a5.9999 5.9999 0 0 0-6.0001 5.9996 5.9999 5.9999 0 0 0 6.0001 6.0002 5.9999 5.9999 0 0 0 6.0002-6.0002 5.9999 5.9999 0 0 0-6.0002-5.9996zm-8.9901 15.701a6 6 0 0 0-6.0002 6.0002 6 6 0 0 0 6.0002 6.0002h2.99v13.367h-2.99a6 6 0 0 0-6.0002 5.9996 6 6 0 0 0 6.0002 6.0002h17.98a6 6 0 0 0 6.0001-6.0002 6 6 0 0 0-6.0001-5.9996h-2.99v-19.367a6.0006 6.0006 0 0 0-6.0002-6.0002z"/></svg>`
        };
        clearTimeout(toastTimer); // Reset toast timer to prevent overlapping

        toastIcon.innerHTML = icons[type] ?? icons.info;
        toastMsg.style.whiteSpace = "pre-line";
        toastMsg.textContent = msg;
        toast.className = `toast ${type}`;
        toast.classList.add("show");
        toast.setAttribute(
            "role",
            type === "success" || type === "info" ? "status" : "alert" // Adjust role based on the selected type
        );

        toastTimer = setTimeout(() => {
            toast.classList.remove("show");
        }, 1800);
    }
});


function requestConversion(data, signal) {
    return fetch("/convert", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify(data),
        signal
    });
}

function fillResult(result) {
    for (const [key, value] of Object.entries(result)) {
        const element = document.querySelector(`[name="${key}"]`);

        if (!element) {
            console.warn(`Element not found: ${key}`);
            continue;
        }

        if (element.type === "radio") {
            const radio = document.querySelector(
                `input[name="${key}"][value="${value}"]`
            );
            const radioChecked = document.querySelector(`input[name="${key}"]:checked`);

            if (radio) {
                radio.checked = true;
            } else if (radio == null) {
                continue;
            } else {
                console.warn(`Radio button not found: ${key} = ${value}`);
                if (radioChecked) radioChecked.checked = false;
            }
        } else {
            element.value = value;
        }
    }
}

function validateForm(form) {
    form.querySelectorAll("input").forEach(input => {
        input.setCustomValidity("");
    });

    switch (form.elements.namedItem("convertID").value) {
        case "WGS_DD":
            return validateWGS_DD(form);
        case "WGS_DMS":
            return validateWGS_DMS(form);
        case "UTM":
            return validateUTM(form);
        default:
            return false;
    }
}

function validateNumber(input, min, max, fieldName, options = {}) {
    const value = input.value.trim();
    let error = "";

    if (value === "") {
        error = `${fieldName} must be filled with a valid number.`;
    } else {
        const number = Number(value);

        if (!Number.isFinite(number)) {
            error = `${fieldName} must be a valid number.`;
        } else if (number < min || number > max) {
            error = `${fieldName} must be between ${min} and ${max}.`;
        } else if (options.exclusiveMax && number >= max) {
            error = `${fieldName} must be less than ${max}.`;
        } else if (options.integer && !Number.isInteger(number)) {
            error = `${fieldName} must be an integer.`;
        }
    }

    input.setCustomValidity(error);
    return error === "";
}

function validateWGS_DD(form) {
    const latitude = form.elements.namedItem("WGS_Lat");
    const longitude = form.elements.namedItem("WGS_Long");

    validateNumber(latitude, -90, 90, "Latitude");
    validateNumber(longitude, -180, 180, "Longitude");

    return form.checkValidity();
}

function validateDMSAxis(degrees, minutes, seconds, maxDegrees, name) {
    const dValid = validateNumber(degrees, -maxDegrees, maxDegrees, `${name} degrees`, {integer: true});
    const mValid = validateNumber(minutes, 0, 59, `${name} minutes`, {integer: true});
    const sValid = validateNumber(seconds, 0, 60, `${name} seconds`, {exclusiveMax: true});

    if (dValid && mValid && sValid) {
        const d = Number(degrees.value);
        const m = Number(minutes.value);
        const s = Number(seconds.value);

        if (Math.abs(d) === maxDegrees && (m !== 0 || s !== 0)) {
            degrees.setCustomValidity(`${name} cannot have minutes and seconds at ${maxDegrees} degrees`);
        }
    }
}

function validateWGS_DMS(form) {
    const latD = form.elements.namedItem("WGS_Lat_D");
    const latM = form.elements.namedItem("WGS_Lat_M");
    const latS = form.elements.namedItem("WGS_Lat_S");

    const lonD = form.elements.namedItem("WGS_Long_D");
    const lonM = form.elements.namedItem("WGS_Long_M");
    const lonS = form.elements.namedItem("WGS_Long_S");

    validateDMSAxis(latD, latM, latS, 90, "Latitude");
    validateDMSAxis(lonD, lonM, lonS, 180, "Longitude");

    return form.checkValidity();
}

function validateUTM(form) {
    const easting = form.elements.namedItem("UTM_X");
    const northing = form.elements.namedItem("UTM_Y");
    const zone = form.elements.namedItem("UTM_Zone");
    const hemisphere = form.querySelector('input[name="UTM_hemisphere"]:checked');

    validateNumber(easting, 100000, 900000, "Easting (X)");
    validateNumber(northing, 0, 10000000, "Northing (Y)");
    validateNumber(zone, 1, 60, "UTM Zone", {integer: true});

    if (!hemisphere) {
        const firstRadio = form.querySelector('input[name="UTM_hemisphere"]');

        firstRadio.setCustomValidity("Please select a hemisphere.");
    }

    return form.checkValidity();
}

// Normalize longitude to the range of -180 to 180
function normalizeLongitude(lon) {
    return ((lon + 180) % 360 + 360) % 360 -180; // Normalization formula is generated using ChatGPT
}

// Checks whether specified keys exist in the record or not
function hasValues(record, keys) {
    return keys.every(key => record[key] != null);
}