// Read the Mac's current link without collecting SSID or BSSID.

import Foundation
import CoreWLAN

func fail(_ message: String) -> Never {
    FileHandle.standardError.write(Data((message + "\n").utf8))
    exit(1)
}

let client = CWWiFiClient.shared()

guard let wifi = client.interface() else {
    fail("No default Wi-Fi interface found.")
}

guard wifi.powerOn() else {
    fail("Wi-Fi is off. Turn it on and connect to your hotspot.")
}

let channel = wifi.wlanChannel()
let mode = wifi.activePHYMode()

if channel == nil && mode == .modeNone {
    fail("No active Wi-Fi link detected. Check your hotspot connection.")
}

var fields: [String: Any] = [
    "captured_at_utc": ISO8601DateFormatter().string(from: Date()),
    "rssi_dbm": wifi.rssiValue(),
    "noise_dbm": wifi.noiseMeasurement()
]

if let name = wifi.interfaceName {
    fields["interface"] = name
}

let tx = wifi.transmitRate()

if tx.isFinite && tx > 0 {
    fields["tx_rate_mbps"] = tx
}

if let ch = channel {

    fields["channel"] = ch.channelNumber

    switch ch.channelBand {
    case .band2GHz:
        fields["band_ghz"] = 2.4
    case .band5GHz:
        fields["band_ghz"] = 5
    case .band6GHz:
        fields["band_ghz"] = 6
    default:
        break
    }

    switch ch.channelWidth {
    case .width20MHz:
        fields["width_mhz"] = 20
    case .width40MHz:
        fields["width_mhz"] = 40
    case .width80MHz:
        fields["width_mhz"] = 80
    case .width160MHz:
        fields["width_mhz"] = 160
    default:
        break
    }
}

switch mode {
case .mode11a:
    fields["phy"] = "802.11a"
case .mode11b:
    fields["phy"] = "802.11b"
case .mode11g:
    fields["phy"] = "802.11g"
case .mode11n:
    fields["phy"] = "802.11n"
case .mode11ac:
    fields["phy"] = "802.11ac"
case .mode11ax:
    fields["phy"] = "802.11ax"
default:
    break
}

do {
    let output = try JSONSerialization.data(
        withJSONObject: fields,
        options: [.sortedKeys]
    )

    FileHandle.standardOutput.write(output)
    FileHandle.standardOutput.write(Data("\n".utf8))

} catch {
    fail("Could not encode the Wi-Fi snapshot.")
}
