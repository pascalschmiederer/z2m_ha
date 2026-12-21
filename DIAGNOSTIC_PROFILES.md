# Configurable device diagnostics (Issue #1)

Experimental branch: `feature/device-diagnostic-profiles`.
Manifest test version: `1.20.0b5`.

Device policies also apply to manual device and network-test assessments. The
regression checks below are simulated software checks; this test version is not a
complete acceptance of Issue #1 in a physical Home Assistant/Zigbee2MQTT installation.

## Installing through HACS

HACS supports public GitHub repositories, not an internal Forgejo remote. The local
manifest version alone does not publish an installable HACS version.

Every push to `dev` or `feature/device-diagnostic-profiles` on GitHub is published as
a **pre-release** by `.github/workflows/dev-release.yml`, provided the JavaScript and
naming tests pass. It gets the next free version (`v1.20.0b5`, `v1.20.0b6`, ...); any
further bump lives on the tag only, so the branch's own manifest keeps its version. GitHub
Actions must be enabled once in the fork's **Actions** tab.

1. In HACS, add `https://github.com/pascalschmiederer/z2m_ha` as a custom repository
   of type **Integration**. The upstream repository does not contain these builds.
2. Open it, choose **Redownload → Need a different version?** and select the test
   version. If the client offers a beta-version switch, enable it to expose
   pre-releases and be told about new ones.
3. Restart Home Assistant and reload the browser.

HACS offers releases, not arbitrary branches. To test directly from Forgejo, use the
manual installation below instead.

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
Empty numeric fields inherit. Selecting warnings to suppress automatically switches
off **Inherit warning exclusions**. Turn inheritance back on to use the parent's
list; an empty selection with inheritance off explicitly enables every warning.
With inheritance on, the list immediately displays the effective parent exclusions
and names their source. A device uses its selected profile's list, falling back to
the global list when that profile inherits; a profile uses the global list. In the
global editor the switch is labelled **Use built-in warning defaults** and means
no exclusions. Switching inheritance off restores the last custom selection, or
starts from the inherited list if no custom selection has been entered. Changing
the device profile updates inherited exclusions immediately and retains other edits.
Saving inherited exclusions leaves no override, so future parent changes still apply.

A custom typical/p95 response limit also becomes the corresponding occasional-delay
limit when no occasional-delay value is explicitly configured anywhere in the
inheritance chain. For example, a thermostat profile with response limits of
1500/25000 ms no longer retains the hidden 200/500 ms yellow boundaries. Set an
explicit occasional-delay value if an earlier yellow warning is wanted. Without
custom response limits, the original built-in warning boundaries remain in effect.

**Device offline** excludes the diagnostic availability warning (and a duplicate
silent-router warning while offline). **Device not answering** excludes no-answer
warnings and health-window silence; retry and report-loss warnings remain enabled
unless separately excluded. Device availability and individual failed test results
remain visible as facts. Network-test answer counts also remain factual when their
warning is excluded.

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
8. Keep the settings section expanded while changing profiles, editing values,
   receiving telemetry and saving. Check that edits and expansion are retained.
9. Assign response limits of 1500/25000 ms to thermostats with empty occasional-delay
   fields. Compare actual readings against the effective limits. Check overview,
   device, map and history, then configure an explicit earlier yellow boundary.
10. Exclude **Device offline** / **Device not answering** and check that other
    warnings still work and the raw failures and availability remain visible.

Automated software tests cover policy validation, inheritance, persistence, untouched
raw history, thresholds, WebSocket configuration, form submission, map signal tones
and automatic-probe exclusions with manual tests still allowed. Physical-device
behavior must be verified in the target HA/Zigbee2MQTT installation.

## UI regression fixes

The settings fold previously used the selected profile as its identity, so changing
profiles or saving a new one collapsed it. Its identity is now stable; paints capture
the current fold state before replacing markup and ignore queued toggle events from
replaced elements. Form edits survive these paints. Closing the parent pane with X,
Escape or Back resets its nested folds; reopening starts collapsed. Retained markup
and delayed toggle events from a closed pane cannot restore the old expansion state.

Warning selections previously remained inherited unless the inheritance switch was
changed separately, silently discarding the selected exclusions on save. Selection
changes now override inheritance automatically, with readable warning labels.
The form also previously kept displaying the custom selection after inheritance was
enabled. It now shows the inherited list and source immediately, follows profile and
parent changes, and retains the custom draft when toggling inheritance on and off.

Regression coverage includes these form events, closing and reopening the parent
pane, delayed toggles from previous openings, thermostat
profile reassessment in overview/device/history without modifying raw statistics,
independent failure exclusions, preserved retry/loss warnings, and full simulated
network-test runs using the device policy. Focus-error regressions for device,
network and wake-up tests remain part of the panel suite. These checks do not claim
that the target Firefox session or physical thermostats have been verified.

Local validation of these fixes: the complete Python suite passed (280 tests), the
panel harness passed 979 checks, the map harness passed 243 checks, and the timing
extension harness passed 121 checks. The naming checks also passed. All are software
tests; no physical Home Assistant/Zigbee2MQTT acceptance run was performed.
