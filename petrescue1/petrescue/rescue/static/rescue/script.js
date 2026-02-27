async function refreshStats() {
    try {
        const response = await fetch("/api/stats/");
        if (!response.ok) return;
        const data = await response.json();
        const keys = ["total", "pending", "in_progress", "resolved"];
        keys.forEach((key) => {
            const node = document.getElementById(key);
            if (node) {
                node.textContent = data[key];
            }
        });
    } catch (error) {
        // Ignore polling errors to avoid interrupting the user flow.
    }
}

refreshStats();
setInterval(refreshStats, 15000);

const gpsStartBtn = document.getElementById("gps-start");
const gpsStatus = document.getElementById("gps-status");
const latInput = document.querySelector('input[name="latitude"]');
const lngInput = document.querySelector('input[name="longitude"]');
const accInput = document.querySelector('input[name="gps_accuracy_m"]');
const locationInput = document.querySelector('input[name="location"]');
let gpsWatchId = null;

function updateGpsStatus(text, isError = false) {
    if (!gpsStatus) return;
    gpsStatus.textContent = text;
    gpsStatus.style.color = isError ? "#b02939" : "";
}

function syncGpsToForm(position) {
    if (!latInput || !lngInput || !accInput) return;
    const { latitude, longitude, accuracy } = position.coords;
    latInput.value = latitude.toFixed(6);
    lngInput.value = longitude.toFixed(6);
    accInput.value = accuracy.toFixed(2);

    if (locationInput) {
        const current = (locationInput.value || "").trim();
        if (!current || current.startsWith("GPS ")) {
            locationInput.value = `GPS ${latInput.value}, ${lngInput.value}`;
        }
    }

    updateGpsStatus(`Live GPS: ${latInput.value}, ${lngInput.value} (±${Math.round(accuracy)}m)`);
}

function startLiveGps() {
    if (!navigator.geolocation) {
        updateGpsStatus("Geolocation is not supported in this browser.", true);
        return;
    }
    if (gpsWatchId !== null) {
        navigator.geolocation.clearWatch(gpsWatchId);
    }
    updateGpsStatus("Starting GPS...");
    gpsWatchId = navigator.geolocation.watchPosition(
        syncGpsToForm,
        (error) => {
            if (error.code === error.PERMISSION_DENIED) {
                updateGpsStatus("Location permission denied. Enable location access.", true);
                return;
            }
            updateGpsStatus("Could not get live location. Try again outdoors.", true);
        },
        {
            enableHighAccuracy: true,
            maximumAge: 5000,
            timeout: 15000,
        }
    );
}

if (gpsStartBtn) {
    gpsStartBtn.addEventListener("click", startLiveGps);
}
