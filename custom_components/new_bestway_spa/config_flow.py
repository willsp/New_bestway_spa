import logging
import secrets
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import DOMAIN, LOC_HOST_MAP
from .spa_api import authenticate, BestwaySpaAPI, generate_visitor_id

_LOGGER = logging.getLogger(__name__)

class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self):
        """Initialize config flow."""
        super().__init__()
        self._visitor_id = None
        self._location = 'GB'
        self._token = None

    async def async_step_user(self, user_input=None):
        schema = vol.Schema({
            vol.Required("qr_code"): str,
            vol.Required("location"): vol.In(LOC_HOST_MAP.keys()),
        })

        # Text comes from translations/en.json
        if user_input is None:
            return self.async_show_form(
                step_id="user",
                data_schema=schema,
            )

        try:
            qr_code = user_input.get("qr_code", "").strip()
            if not qr_code.startswith("RW_Share_"):
                raise ValueError("invalid_format: qr_code was provided but did not start with RW_Share_")

            self._location = user_input.get("location")
            self._visitor_id = generate_visitor_id()

            client_id = secrets.token_urlsafe(11)[:15].replace('-', '').replace('_', '').lower()

            # Prepare authentication config
            config = {
                "visitor_id": self._visitor_id,
                "client_id": client_id,
                "registration_id": "",
                "push_type": "fcm",
                "location": self._location,
            }

            # Use Home Assistant's shared session
            session = async_get_clientsession(self.hass)

            # Authenticate
            self._token = await authenticate(session, config)

            if not self._token:
                raise TypeError("auth_failed: token returned by authenticate call was falsy")

            config["token"] = self._token
            config["device_id"] = "placeholder"
            config["product_id"] = "placeholder"
            config["device_name"] = "placeholder"

            api = BestwaySpaAPI(session, config)
            device_info = await api.bind_device_qr(qr_code)
            if not device_info:
                raise TypeError("binding_failed: device info returned by bind_device_qr was falsy")

        except Exception as e:
            _LOGGER.error("Configuration exception: %s", str(e), exc_info=True)
            _LOGGER.debug("visitor_id: '%s'; location: '%s'", self._visitor_id, self._location)
            # Determine error type
            if "qr_code_required" in str(e).lower():
                errors = { "base": "qr_code_required" }
            elif "invalid_format" in str(e).lower():
                errors = { "qr_code": "invalid_format" }
            elif "bind" in str(e).lower():
                errors = { "qr_code": "binding_failed" }
            else:
                errors = { "base": "auth_failed" }
            return self.async_show_form(
                step_id="user",
                data_schema=schema,
                errors=errors
            )

        # Success! Proceed to device selection
        # Device selection step will discover devices using visitor_id
        return await self.async_step_select_device()

    async def async_step_select_device(self, user_input=None):
        """Select device from discovered devices.

        Shows picker with all devices found via discovery API.
        Auto-populates all configuration fields from selected device:
        - device_id, product_id, service_region (from device metadata)
        - visitor_id, token (from QR flow)

        This completes the zero-configuration setup experience.
        """

        # Ensure we have credentials from QR flow
        if not self._visitor_id or not self._token:
            return self.async_abort(reason="setup_incomplete")

        # Create API config for device operations
        config = {
            "visitor_id": self._visitor_id,
            "token": self._token,
            "device_id": "placeholder",
            "product_id": "placeholder",
            "device_name": "placeholder",
            "registration_id": "",
            "push_type": "fcm",
            "location": self._location,
        }

        # Discover devices
        if user_input is None:
            try:
                session = async_get_clientsession(self.hass)
                api = BestwaySpaAPI(session, config)
                devices = await api.discover_devices()

                if not devices:
                    return self.async_abort(reason="no_devices_found")

                # Build device picker options
                # Format: "Device Name (Product ID)" with online status indicator
                device_options = {}
                for device in devices:
                    device_id = device["device_id"]
                    device_name = device.get("device_name") or device.get("device_alias") or device.get("nick_name") or "Unknown Device"
                    product_id = device.get("product_id", "Unknown")
                    is_online = device.get("is_online", False)

                    # Add online indicator
                    status_indicator = "🟢" if is_online else "🔴"

                    # Format: "🟢 Device Name (Product ID)"
                    display_name = f"{status_indicator} {device_name} ({product_id})"

                    device_options[device_id] = display_name

                # Show device picker
                return self.async_show_form(
                    step_id="select_device",
                    data_schema=vol.Schema({
                        vol.Required("device_id"): vol.In(device_options)
                    })
                )

            except Exception as e:
                _LOGGER.error("Device discovery failed: %s", str(e))
                return self.async_abort(reason="no_devices_found")

        # Handle device selection
        selected_device_id = user_input["device_id"]

        # Get full device info
        try:
            session = async_get_clientsession(self.hass)
            api = BestwaySpaAPI(session, config)
            device = await api.get_device_info(selected_device_id)

            if not device:
                return self.async_abort(reason="device_not_found")

            # Extract device name (API may use device_name, device_alias, or nick_name)
            device_name = device.get("device_name") or device.get("device_alias") or device.get("nick_name") or "Bestway Spa"

            # Create config entry with all auto-populated fields
            return self.async_create_entry(
                title=device_name,
                data={
                    # Credentials from QR flow
                    "visitor_id": self._visitor_id,
                    "token": self._token,
                    "registration_id": "",  # Not needed with visitor auth
                    "client_id": "",  # Not needed with visitor auth
                    "push_type": "fcm",

                    # Device details from discovery (auto-populated!)
                    "device_id": device["device_id"],
                    "product_id": device.get("product_id", "T53NN8"),  # Fallback to common type
                    "service_region": device.get("service_region", "eu-central-1"),  # Fallback to EU
                    "device_name": device_name,

                    # Optional fields
                    "location": self._location
                }
            )

        except Exception as e:
            _LOGGER.error("Error getting device info: %s", str(e))
            return self.async_abort(reason="device_not_found")

