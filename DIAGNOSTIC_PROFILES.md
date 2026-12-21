# Configurable device diagnostics (Issue #1)

Experimental branch: `feature/device-diagnostic-profiles`.
Manifest test version: `1.20.0b1`.

Known gaps remain in manual test assessment: the network-test summary does not yet
apply device policies, individual-test failure exclusions are coupled, and the quick
response label still has a fixed 150 ms boundary. This test version is not a complete
acceptance of Issue #1.

## Installing through HACS

HACS supports public GitHub repositories, not an internal Forgejo remote. The local
manifest version alone does not publish an installable HACS version.

For installation through the HACS version picker:

1. Publish this branch's committed contents in a public GitHub repository/fork.
2. Create a tag such as `v1.20.0b1` at the versioned commit, and publish a GitHub
   release for that tag marked **pre-release**, rather than a stable release.
3. Configure HACS to use that GitHub repository as a custom repository of type
   **Integration**. The upstream repository will not contain this local branch.
4. Open the repository in HACS, update its information, then choose **Redownload →
   Need a different version?** and select the published test version. If the client
   offers a beta-version switch, enable it to expose pre-releases.
5. Restart Home Assistant and reload the browser.

An arbitrary feature branch is not offered by the normal HACS version picker.
Publishing the manifest change does not itself create a tag or release. To test
directly from Forgejo, use the manual installation below instead.

References: [HACS Git-provider support](https://www.hacs.xyz/docs/faq/other_git_providers/)
and [HACS version selection](https://www.hacs.xyz/docs/use/repositories/dashboard/#downloading-a-specific-version-of-a-repository).

## Trying it in Home Assistant

Install the complete `custom_components/z2m` directory from this branch, reload the
integration (so its Zigbee2MQTT timing extension is updated), and reload the browser.
Changes include Python, panel, map and timing extension code; replacing the panel
alone is insufficient. Existing measurements and hourly/daily history are retained.

Open Diagnostics → settings cog → **Thresholds and profiles**. Choose global
defaults, one of the six supplied profiles, or **Create a profile**. Profiles start
with inherited values; they intentionally do not invent device-specific limits.
Edit a profile's name, thresholds and assigned devices, then save. Profile deletion
returns assigned devices to global defaults while keeping their individual overrides.

Device details and the device diagnostics pane offer **Diagnostic settings for this
device**. Choose a profile and enter only the values that should override it.
**Reset to inherited values** clears overrides and retains the profile assignment.
Empty numeric fields inherit. To override warning exclusions, switch off **Inherit
warning exclusions** and select the warnings to suppress; an empty selection then
explicitly enables every warning.

Inheritance: built-in defaults → global values → profile → device overrides.
Settings are stored in Home Assistant and addressed by IEEE, so renaming a device
does not change its preferences. An admin account is required to save changes.

## Evaluation and collection

Thresholds cover typical and p95 response times, ordinary/severe failed commands,
command and coordinator retries, lost reports, RSSI, LQI, hops, sample counts,
route changes per hour and rejoins per Zigbee2MQTT health-report window. Minimum
sample overrides apply to the sample-based rules. Without an override, existing
rule-specific sample requirements remain in effect. Report numbering must still be
reliable before report loss can be assessed. Missing telemetry is never made up.

Warnings and observation notes can be excluded independently. Raw numeric values,
histograms, counters and stored history are never removed by those exclusions.
Historical cells are evaluated with the current settings; this is not an audit log
of the thresholds in force when a sample was recorded. Health counters such as
rejoins retain Zigbee2MQTT's roughly ten-minute scope, rather than pretending to be
long-term historical measurements.

Background checks have a global master switch plus inherited per-device preferences.
Only eligible mains-powered devices are probed automatically. Turning automatic
checks off for a device leaves manual device and network tests available. Battery
wake-up tests continue to wait for the device's own report.

## Manual acceptance checks

1. Assign a custom profile to several devices and override one device's retry limit.
2. Save, leave the page, rename a device and restart HA: verify the assignments persist.
3. Change a threshold and compare overview, device pane/page, relays, map and timeline.
4. Exclude one warning; verify other warnings and the raw readings remain visible.
5. Disable automatic probes globally through defaults, enable one device through a
   profile, and monitor `bridge/request/z2m_timing` and device probe traffic.
6. Run a manual test on an excluded device. Exercise a battery wake-up test separately.
7. Clear an override and delete a profile; verify the documented inheritance behavior.

Automated software tests cover policy validation, inheritance, persistence, untouched
raw history, thresholds, WebSocket configuration, form submission, map signal tones
and automatic-probe exclusions with manual tests still allowed. Physical-device
behavior must be verified in the target HA/Zigbee2MQTT installation.
