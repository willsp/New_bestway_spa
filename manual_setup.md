# Manual Setup (no longer necessary)

Follow instructions in README installation, then do this stuff..

## Prerequisites

### Required Equipment
- A **PC or Mac** with [Charles Proxy](https://www.charlesproxy.com/download/) installed
- Two smartphones (Android or iOS):
  - **Phone A**: with the Bestway Smart Hub app installed and already connected to your spa (used to share the QR code)
  - **Phone B**: used to capture traffic through Charles Proxy (the SSL certificate will be installed on this device)

## On Phone B you must use an older version of the application (Bestway Connect 1.0.4) which you can download from APKPURE in order to be able to sniff the traffic.


### Network
- PC and both smartphones must be connected to the **same Wi-Fi network**

---

## Step 1 – Setup Charles Proxy

1. Launch **Charles Proxy** on your PC
2. Go to `Proxy > Proxy Settings` and note the HTTP port (default: `8888`)
3. Go to `Help > SSL Proxying > Install Charles Root Certificate` (install it on your PC)

---

## Step 2 – Configure Phone B

### A. Set Wi-Fi Proxy
- On **Phone B**, go to Wi-Fi settings
- Long press the connected network > Modify > Advanced options
- Set Proxy to **Manual**:
  - **Proxy host**: your PC’s IP address
  - **Port**: `8888`

### B. Install SSL Certificate
> Required to decrypt HTTPS traffic

#### Android (to be confirmed)
- Visit `http://charlesproxy.com/getssl` on Phone B
- Download the certificate
- Install it: `Settings > Security > Encryption & credentials > Install from storage`

#### iOS
- Open Safari: [https://chls.pro/ssl](https://chls.pro/ssl)
- Accept and install the profile
- Go to: `Settings > General > VPN & Device Management > Charles Proxy CA`
- Enable in: `Settings > General > About > Certificate Trust Settings`

---

## Step 3 – Enable SSL Proxying

In Charles:
1. Go to `Proxy > SSL Proxying Settings`
2. Click **Add**
3. Set:
   - Host: `*`
   - Port: `443`

---

## Step 4 – Capture the Data

# ⚠️*It is important to follow these steps in this direction in order to recover all the necessary identifiers.*

1. Start recording in Charles (click the **●** button)
2. Install the Bestway Smart Hub app on **Phone B**
3. Open the Bestway Smart Hub
4. Select **United Kingdom** region and scan the QR code
5. Watch for requests like `thing_shadow`, `command`, or to `api.bestwaycorp`

---

## Step 5 – Retrieve Credentials

1. Look for a **POST** request to `/enduser/visitor`:
   - [https://smarthub-eu.bestwaycorp.com](https://smarthub-eu.bestwaycorp.com)
2. Open it and check **Request > JSON** or **Text**

### Useful credentials to extract:
- `visitor_id`
- `client_id` (for Android)
- `device_id`
- `product_id`

### Additional:
- `registration_id` and `client_id` can be found in `/api/enduser/visitor`
- `device_id` and `product_id` may be in `/api/enduser/home/room/devices`

---

## Cleanup

- Disable the proxy on Phone B
- Remove the Charles SSL certificate if no longer needed

---

## Configuration Options

| Field            | Required | Notes                                      |
|------------------|----------|--------------------------------------------|
| `device_name`    | ✅       | Display name in Home Assistant             |
| `visitor_id`     | ✅       | From intercepted app traffic               |
| `registration_id`| ✅       | Same as above                              |
| `client_id`      | ❌       | Only for Android (`push_type = fcm`)       |
| `device_id`      | ✅       | Needed to control the spa                  |
| `product_id`     | ✅       | Needed to control the spa                  |
| `push_type`      | ❌       | `fcm` (Android) or `apns` (iOS), default `fcm` |

