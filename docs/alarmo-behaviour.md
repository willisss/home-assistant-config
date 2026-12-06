# Alarmo Behaviour

The alarm system is meant to be calm, predictable, and security-first. It should arm naturally when the house settles, stay armed unless there is a deliberate reason to change state, and escalate clearly when a real night intrusion pattern is detected.

## Objective

The alarm system should protect the house without turning normal life into ceremony.

Its priorities are:

- keep the house protected in a way that fits daily routines
- arm night mode passively when bedtime is obvious
- keep an already-armed system aligned with whether someone is home
- warn clearly before night arming
- escalate decisively when a real night intrusion signal is sustained
- avoid noisy, fragile dependencies that stop the system from doing the simple right thing

## Core Model

The preferred mental model is simple:

**Disarmed** when the house is intentionally open and unmanaged.

**Armed Home** when someone is home and the perimeter should be watched without turning the house into a trap.

**Armed Away** when nobody is home and the house should remain fully armed.

**Armed Night** when the house has settled for sleep and the perimeter should stay protected while preserving a sensible morning exit.

**Triggered** only when a real night intrusion pattern is detected, with visible and audible escalation.

The normal safe states are `armed_home`, `armed_away`, and `armed_night`. The system should spend most of its time in a stable armed state rather than bouncing between modes.

## Main Inputs

The alarm behaviour depends mainly on:

- Alarmo state
- Rich and Amy presence
- a watched set of key indoor lights
- kitchen or dining morning motion
- critical person-occupancy sensors around entry and perimeter zones
- front and back door lock state for spoken bedtime context
- the night-mode latch

The bedtime flow now intentionally ignores Apple TV and media state. Those signals added noise and broke the simplicity of the security path.

## Bedtime Behaviour

Night mode should arm passively when the house settles dark.

The system watches a practical set of key indoor lights. If they are all off during the bedtime window, the system treats that as the main “the day is done” signal.

For the normal bedtime path:

- watched lights go off and stay off briefly
- a bedroom voice message announces that night mode will arm in 2 minutes
- the message includes the current front and back door lock status in plain language
- after the warning delay, the system re-checks the same dark-house and presence conditions
- if the house still qualifies, Alarmo moves to `armed_night`

There is also a silent late fallback:

- if the house is still dark at `01:00`
- and Alarmo is still eligible to move into night mode
- it arms without a spoken warning

The bedtime path should feel passive and obvious, not fiddly.

## Night Latch Behaviour

Once night mode is armed, it should feel sticky.

The `alarmo_night_mode_latched` helper prevents the bedtime auto-arm flow from re-triggering again and again after the house is already in night mode.

In practice this means:

- bedtime auto-arm only starts if the latch is off
- entering `armed_night` turns the latch on
- leaving `armed_night` turns the latch off
- restart or reload should re-sync the latch with the actual Alarmo state

This keeps later light changes from being misread as a new bedtime event.

## Morning Exit Behaviour

Night mode should end naturally in the morning without fully disarming the house by accident.

When kitchen or dining motion is sustained in the morning window, the system should leave `armed_night` and move to the appropriate daytime armed state:

- if someone is home, move to `armed_home`
- if nobody is home, move to `armed_away`

This preserves protection while acknowledging that the house has started the day.

## Presence Behaviour

Presence mode should align an already-armed system with whether people are home. It should not become its own arming engine.

### Presence-source hygiene

Rich's Person entity deliberately uses `device_tracker.iphone17pro` only. The
MacBook tracker (`device_tracker.m5mbp`) is excluded: its stale off-site location
previously overrode the iPhone's accurate Home-zone GPS state and falsely reported
Rich as away. Do not add non-phone location trackers to the Person record without
validating their update behaviour and location accuracy.

The intended rules are:

- if the system is `armed_away` and someone is home, soften to `armed_home`
- if the system is `armed_home` and both primary phones have been continuously
  `not_home` for 30 minutes, raise to `armed_away`
- do not arm a disarmed house just because presence changed
- do not disarm on arrival

The confidence layer uses the dedicated primary phone trackers
`device_tracker.iphone17pro` (Rich) and `device_tracker.amy_iphone_17` (Amy), not
the Person entities. It exposes three observable states through
`sensor.alarmo_presence_confidence`:

- `someone_home`: either primary phone is Home; Away changes to Home immediately
- `everyone_reliably_away`: both primary phones have stayed explicitly `not_home`
  for 30 minutes; Home may change to Away
- `uncertainty_hold`: a `StatZon*`, `unknown`, or `unavailable` state is present;
  the current Alarmo mode is held

The ten-minute reconciliation run reads only those debounced helpers. It cannot
bypass the 30-minute Away requirement.

Occupancy simulation should follow this logic:

- on when the system is effectively in away mode and nobody is home
- off when someone is home or the system is not acting away

## Armed Home Behaviour

`armed_home` is a perimeter-awareness mode, not a siren-happy mode.

No camera or contact sensor is bound directly to Alarmo in Home mode. In particular,
the backyard gate contact is deliberately excluded from Home mode. Home is therefore
an awareness posture, never a camera-driven alarm posture.

When armed home is active, the system may give calm spoken awareness alerts for events like:

- a car arriving in the driveway
- a person in the yard or driveway
- a backyard gate opening

This mode is meant to be informative rather than dramatic. It should use cooldowns so the house does not get chatty.

## Camera Intrusion and Evidence Contract

This is the implemented camera-alarm policy as of 2026-08-24. It is intentionally
one small, named set rather than a loose collection of occupancy sensors.

| Zone | Frigate camera | Alarm use |
| --- | --- | --- |
| Front Porch entry critical | front_door | Away and Night |
| Side Window entry critical | cornford_side | Away and Night |
| Laundry entry critical | deck_stairs | Away and Night |
| Deck entry critical | deck | Away and Night |
| Deck stairs entry critical | deck_stairs | Away and Night |
| Back Gate entry critical | backyard | Away and Night |

Every item in this set is a Frigate `person` occupancy sensor. The Back Gate camera
zone is distinct from the physical backyard-gate contact.

The trigger contract is:

- **Home:** none of these sensors can trigger Alarmo.
- **Away:** the six sensors are direct Alarmo motion sensors with the existing
  60-second entry delay. A qualified person zone starts the normal Alarmo pending
  path; it does not bypass it with an immediate automation call.
- **Night:** the same six sensors must remain on for 5 seconds. They then trigger
  Alarmo immediately, turn on the bedroom light, and send iOS critical
  notifications.
- **Physical backyard-gate contact:** remains a higher-trust direct Alarmo input in
  Away and Night only. It is not active in Home.

The old `binary_sensor.deck_person_occupancy` trigger is explicitly retired. It was
a broad raw occupancy input and must not be reintroduced as an Alarmo trigger.

### Frigate evidence retention

The live Frigate add-on is configured to retain evidence only for review **alerts**
created by the six entry-critical zones:

- the five relevant cameras have `detect` and `record` roles
- each alert has 10 seconds of pre-capture and 10 seconds of post-capture
- alert video and zone-qualified snapshots are retained for 14 days
- continuous recording and generic motion retention are both zero days

This means the evidence policy is narrow: a critical-zone person alert retains a
clip and snapshot; ordinary motion and awareness zones do not create a new video
retention burden. The live Frigate configuration is
`/addon_configs/ccab4aaf_frigate-fa/config.yml`; the repository copy under
`config/addons/frigate/` is historical and must not be treated as the source of
truth until it is reconciled.

## Night Intrusion Behaviour

`armed_night` is the higher-consequence mode.

Two kinds of behaviour matter here.

### 1. Door-unlock warning

If the front or back door unlocks while in night mode, the system gives a short, visible kitchen and dining light warning. This is a warning cue, not a full alarm trigger.

### 2. Sustained person detection

If one of the six approved Frigate critical-zone person sensors stays on for 5
seconds while Alarmo is in `armed_night`, the system treats that as a real intrusion
pattern.

The intended sequence is:

- turn on the bedroom light
- trigger Alarmo
- send one critical phone notification naming the zone and saying that a person
  was detected continuously for 5 seconds
- start the triggered escalation flow

This is deliberately stricter than a single motion blip.

## Triggered Escalation Behaviour

When Alarmo enters `triggered`, the system should escalate in stages rather than detonating everything instantly.

The current shape is:

- immediate light escalation
- a short grace period
- a brief siren burst if still triggered
- a pause
- a longer siren burst if still triggered

### Trigger notification provenance

Every alarm sends one iOS critical notification to Rich and Amy that identifies
the triggering activity:

- a Night camera alarm says `Person detected for 5 seconds` and names the exact
  Frigate critical zone
- a direct Alarmo sensor trigger (including Away camera sensors and the physical
  gate contact) uses Alarmo's recorded `open_sensors` source and says whether a
  person was detected or a contact opened
- a manual or external service trigger is labelled as such when Alarmo has no
  sensor source to report

The Night-camera marker suppresses the generic direct-trigger notification, so
that path produces one clear notification rather than two.

If the trigger clears, outputs should shut down cleanly. Visible and audible alarm devices should not continue running after Alarmo has left the triggered state.

## Auto De-escalation

Night mode should remain protective without staying hysterical forever.

If a Night alarm was started by the sustained critical-camera rule, Alarmo has been
triggered for 20 seconds, and all six approved zones have stayed clear for 15
seconds, the system may re-arm Night mode instead of remaining fully triggered.

This must never run for an Away alarm or a physical-contact alarm. The
`alarmo_night_camera_trigger` marker is set immediately before the Night camera
automation triggers Alarmo, and cleared whenever Alarmo leaves `triggered`.

That allows the house to calm back down while still staying armed.

## Levers

These are the main behavioural levers to think about:

`Bedtime light set`
: Which lights define “the house has settled.”

`Bedtime window`
: The hours in which lights-out can arm night mode.

`Warning delay`
: The spoken countdown before night mode arms.

`Final fallback time`
: The last quiet catch-net for missed bedtime triggers.

`Night latch`
: Prevents repeated or accidental re-entry after night mode is already active.

`Morning motion window`
: Defines when the house should leave night mode and move into a daytime armed state.

`Presence mode enabled`
: Controls whether armed-home and armed-away can follow presence automatically.

`Critical occupancy duration`
: How long a person signal must persist before night mode triggers a real alarm.

`Alert cooldowns`
: Keep armed-home voice awareness from becoming noise.

## Operating Principles

A few principles matter more than cleverness:

- simple, local signals beat brittle “smart” dependencies
- the house being dark is a better bedtime signal than media-state interpretation
- `Hold the armed state` is usually better than unnecessary mode churn
- once night mode is armed, it should require a deliberate state change to leave that posture
- security fallbacks should default toward protection, not toward doing nothing

## Dashboard Language

The alarm dashboard or status text should make the system easy to read in plain terms:

- current alarm mode
- whether night latch is on
- whether bedtime conditions are currently satisfied
- whether the house is waiting in a warning countdown
- last reason the mode changed
- whether presence mode is active
- whether occupancy simulation is on

For same-day dashboard or notification context, use Brisbane/AEST `HH:MM`. Full timestamps are fine for logs and history.

## Current Caveats

The system is strongest when it relies on direct house-state signals: lights, presence, locks, motion, and Alarmo mode.

Media-device state proved too noisy to act as a hard security dependency, so it has been removed from the night-arm path.

The next useful improvement is observability rather than complexity: clearer “why it did or didn’t arm” status on the dashboard, so bedtime misses are easier to diagnose without log-diving.

## Acceptance Check After the Next Test Event

For a controlled walk through each approved zone, confirm all of the following in
Frigate before calling the policy proven:

1. a review item is classified as an **alert** and names the expected critical zone;
2. the alert has a playable clip with the expected 10 seconds before and after;
3. the matching snapshot is present; and
4. the Alarmo mode follows the contract above (Away pending for 60 seconds; Night
   immediate only after 5 seconds sustained).
