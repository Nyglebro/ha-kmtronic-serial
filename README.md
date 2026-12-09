# KMtronic Serial

Eight local relay switches for Home Assistant Core on Linux. Version 0.1.0 targets the eight-channel board whose status reply is exactly eight binary bytes. The supplied MagicCubeAura observations confirm the all-off and relay-1-on frames. Integration installation and operation on a physical Cube still need validation.

## Install

On systems running HACS, once this repository has been published, add its GitHub URL under **HACS → menu → Custom repositories**, choose **Integration**, download **KMtronic Serial**, and restart Home Assistant. The proposed repository is `Nyglebro/ha-kmtronic-serial`. For a local install, copy the entire `custom_components/kmtronic_serial` directory into the active Home Assistant configuration directory's `custom_components` folder, then restart Core. Core needs access to the pinned pySerial dependency.

Open **Settings → Devices & services → Add integration → KMtronic Serial**. Select the persistent device or enter its path. On the reported Cube it is:

```
/dev/serial/by-id/usb-FTDI_FT232R_USB_UART_BG012GRT-if00-port0
```

The Home Assistant service account needs read/write permission on the resolved device. On DietPi, inspect its group with `ls -lL /dev/serial/by-id/*` and check the service account's groups. If adding device-group membership, restart the Core service for it to take effect. Close any serial terminal using the port. Setup reads status only. The device page lists Relay 1 through Relay 8, which can be renamed in Home Assistant.

## Protocol and recovery

9600 baud, eight data bits, no parity, one stop bit, no flow control. Frames are raw bytes. A switch request sends FF, the channel number (1 through 8), then 01 or 00. FF 09 00 requests the full snapshot, in channel order. Reads allow 400 ms for eight bytes and check for a ninth. A successful command requires the addressed state to match its readback. All switches update from the same snapshot. Polling runs every ten seconds. A timeout, unexpected reply or verification failure marks the switches unavailable. The next poll opens the port again and reads actual state. No pending command is replayed. Setup, restart, reconnect and unload do not intentionally change relay outputs.

### Four-channel models

The USB4REL_BOX command table specifies four binary status bytes. The R2S4CR RS232 table specifies four as well, although its sample terminal screenshot shows eight. These models are outside this release's scope. Select the integration only for a known eight-channel board. A status reply cannot identify the physical model. [USB four-channel manual](https://info.kmtronic.com/manuals/user_manuals/USB4REL_BOX_USB_FOUR_CHANNEL_RELAY.pdf) · [RS232 four-channel manual](https://info.kmtronic.com/manuals/user_manuals/R2S4CR_RS232_FOUR_CHANNEL_RELAY.pdf)

## Irrigation and failure modes

Configure irrigation schedules, interlocks and run durations separately in Home Assistant. An unavailable switch can correspond to an energized relay. Loss of USB, a host crash or a stopped automation can prevent an OFF command from reaching the board. Reported state confirms controller logic only. A stuck contact, valve position or actual water flow requires independent feedback. Where a maximum watering time matters, use an independent hardware cutoff and verify the installation's power-loss behavior.

## Verification

Run `python -m unittest discover -s tests -v` from the repository root. These software tests simulate the board. For commissioning, isolate the irrigation loads, record initial states, verify each switch against its physical channel, then unplug and reconnect the adapter and check unavailable/recovery behavior. Reconnect loads only after confirming channel assignments and the independent cutoff.
