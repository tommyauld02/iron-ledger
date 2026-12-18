# The iPhone app

MNTL D&T in the App Store is the same `mntl-dt.html`, wrapped by
[Capacitor](https://capacitorjs.com) in a small native shell (`ios/`). It is a
wrap, not a rewrite: the HTML file stays the one source of truth,
`./verify.sh` keeps guarding it, and the Pages web app carries on unchanged.
Android comes later as its own track and will sit beside it as `android/`;
nothing here is iPhone-only except the `ios/` folder itself.

## What is where

```
package.json            Capacitor 8.5.3, @capacitor/preferences 8.0.1,
                        @capacitor/haptics 8.0.2, @capacitor/local-notifications
                        8.3.1, @capacitor/filesystem 8.1.5 and
                        @capgo/capacitor-updater 8.52.1, pinned exactly
capacitor.config.json   app id, the name under the icon, webDir, the updater's settings
tools/make-www.mjs      assembles www/ from mntl-dt.html, fonts/, icons/, vendor/,
                        and the live-update manifest Pages publishes
tools/shell-version.py  the shell's version and its ledger, ios/shell-versions.json
ios/App/App/HealthStepsPlugin.swift   steps from Apple Health, read only (shell 1.4)
ios/App/App/KeyboardResetPlugin.swift tells the WebView a keyboard has gone (shell 1.5)
ios/App/App/MainViewController.swift  Capacitor's view controller, registering both
ios/App/App/App.entitlements          the HealthKit capability (shell 1.4)
www/                    generated, never committed (the same rule as dist/)
ios/App/                the Xcode project; Swift Package Manager, no CocoaPods
ios/App/App/public/     Capacitor's copy of www/, generated, never committed
ios/ExportOptions.plist how the TestFlight workflow signs and uploads
.github/workflows/testflight.yml   builds on GitHub's Mac and uploads to TestFlight
.github/workflows/ios-build.yml    compiles the app, unsigned, on pull requests
```

`www/` holds `mntl-dt.html` as `index.html`, beside `fonts/`, `icons/`,
`vendor/` and the manifest. Left out on purpose: `sw.js` (the app ships its
own files and never registers a service worker) and `media/` (the b69
walkthrough video, which no longer shows in What's new).

The app's icon is `ios/App/App/Assets.xcassets/AppIcon.appiconset/AppIcon-512@2x.png`,
made by `tools/make-icons.py` with the others. Never hand-draw it.

## Settled once, and why

- **Bundle ID `app.mntldt`.** Permanent once the first build reaches App Store
  Connect. It is the reverse of a domain (`mntldt.app`, which appeared free on
  2026-10-21), which is Apple's convention; buying the domain is not required
  for the ID to work.
- **iPhone only.** `TARGETED_DEVICE_FAMILY = 1`, so there is no iPad review
  and no iPad screenshots. Portrait only, as the web app's manifest says.
- **`ITSAppUsesNonExemptEncryption` is NO.** The app uses only the standard
  HTTPS the system provides (the food finder's relay). Nothing in it bundles
  encryption, which is also one reason the log is not kept in SQLite: the
  community SQLite plugin brings SQLCipher with it. The live-update plugin
  only hashes files (SHA-256, with Apple's own CryptoKit); its optional
  encrypted bundles are not used.
- **The camera** is asked for with words saying what it is for: pictures of
  barcodes and labels, read on the phone and not kept or sent anywhere, and
  progress photos, kept on the phone and never sent anywhere. iOS stops an
  app that opens the camera without them. Until shell 1.3 the words said the
  pictures were not kept, which progress photos made untrue, so they changed
  with the photos. Changing them again is a store build.
- **Apple Health is read only, and steps only** (shell 1.4). The app asks
  to read the step count and to share nothing, so iOS shows a read-only
  request. The words in `NSHealthShareUsageDescription` say what is read,
  that nothing is written, and that the numbers stay on the phone.
  `NSHealthUpdateUsageDescription` is there too, though nothing is written
  and iOS never shows it: App Store Connect refuses any app with the
  HealthKit entitlement that lacks it ("Missing purpose string in
  Info.plist"), which is how *Build for TestFlight* #11 failed at export.
  Its words say the app never writes to Health and only reads steps. `App.entitlements` turns on
  HealthKit with an empty `healthkit.access` list (no clinical records).
  Reading anything else, such as workouts, would change the permission and
  so be a store build.
- **No photo library permission.** *Choose one* on the Progress tab is a plain
  file input. iOS answers it with its own photo picker (PHPicker), which runs
  outside the app and hands over only the photo picked, so there is nothing
  to ask and no `NSPhotoLibraryUsageDescription`. Nothing in the app reaches
  the library itself: the plugins link no Photos framework. Saving a photo
  *into* the library would need `NSPhotoLibraryAddUsageDescription`, and a
  store build.
- **Every purpose string Apple's upload asks for is checked before the
  upload asks.** A missing one is only found at the end of a TestFlight run,
  after the archive is built. `tests/native.py` reads what the shell's Swift,
  the plugins' (where `node_modules` is installed), the entitlements and the
  page use (HealthKit, the camera, and a row for each other protected API)
  and fails if `Info.plist` lacks the key that needs. Adding a permission
  means adding its row.
- **The privacy manifest** (`ios/App/App/PrivacyInfo.xcprivacy`, from shell
  1.3) gives Apple a reason for each "required reason" API the app's code
  uses. App Store Connect refuses an upload that uses one without a reason
  (ITMS-91053). Shells 1.0 to 1.2 went up without one. Three are used, none
  to identify anyone:
  - **UserDefaults, CA92.1** (the app's own settings): the log through
    `@capacitor/preferences`, the quick action in `SceneDelegate.swift`, the
    updater's own state.
  - **File timestamps, C617.1** (files in the app's own container): the
    filesystem library, and the updater tidying its downloaded builds.
  - **Disk space, E174.1** (room to write files): the updater checks free
    space before it downloads a build.

  It also declares what the App Privacy answers in App Store Connect say: the
  words typed into *Ask an agent* (Other User Content), for app
  functionality, not linked to the person, no tracking. If those answers
  change, this file changes with them, in a store build. Steps from Apple
  Health (shell 1.4) add nothing here: Apple counts data as collected only
  when it leaves the phone for the developer or a partner, and the steps
  never do (only *Send a copy*, which the person sends themselves). HealthKit
  is not a "required reason" API either. `tests/native.py`
  checks that Xcode bundles the file, that it says the above, and that every
  such API in the shell's and the plugins' own Swift is declared. It reads
  the plugins from `node_modules`, so that last check covers them only where
  `npm install` has run, not in CI's verify job. Adding a plugin means
  running `native` locally first.
- **The launch screen** is a plain background in the phone's light or dark,
  not Capacitor's logo.
- **`capacitor://localhost`** is the app's address on iPhone (Capacitor's
  default), and it is in the relay's `ALLOWED_ORIGINS`. Without it the relay
  answers 403, Ask an agent says it cannot reach the food finder, and the
  pantry, barcodes and label reading all still work.

## What only the iPhone app does

Added in b85 (shell 1.2), partly so the app is more to Apple's reviewers than a
website in a wrapper (guideline 4.2). `tests/native.py` checks all three with a
stand-in for the plugins; the feel of them is on the list below.

- **The rest alert**: `docs/gym.md` (*The rest alert tells a phone in a pocket*).
- **Haptics**: `buzz()` in `mntl-dt.html`. A tap for food or a set going in, a
  stronger one when Undo is offered, a double buzz when rest is up, a firm one
  when the save bar goes up. iOS's System Haptics switch turns them off, so the
  app has no switch of its own. `notify()` does not buzz: the app also uses it
  for things nobody just did, such as an update arriving.
- **Quick actions on the icon**: `UIApplicationShortcutItems` in `Info.plist`,
  fixed in the app so they are there before it is first opened. No plugin:
  `SceneDelegate.swift` writes the choice to `UserDefaults` under
  `CapacitorStorage.mntl-quick-action`, where `@capacitor/preferences` reads it,
  and rings the page with a `mntlquickaction` window event. The page reads it once
  the app is open, so it never gets past the age check. Changing a title or
  adding one needs a store build.
- **Reminders (b108)**: no food logged by an evening time, and a weigh-in in
  the morning, in Settings → Reminders, each off until turned on. They use the
  same `@capacitor/local-notifications` as the rest alert, so they came in a
  live update, not a store build. The app cannot run in the background, so
  `remSync()` books each one ahead for the next fourteen days (`REM_DAYS`), as
  one-off notifications with ids `7100000` + the day's number (food) and
  `7200000` + it (weigh-in), from b120 `7250000` + the day a check-in falls
  due (the only one booked past the fourteen days, up to 28, so it's there from
  the check-in that starts the count; `docs/progress.md`), and books again after every save (`remSoon()`, a
  moment later, so a run of sets books once), on opening and on coming back.
  Each run takes off every id in its range and books what is wanted
  (`remWanted()`): a day that already has food loses its evening reminder, and
  a day with a weight its weigh-in. Somebody who stops opening the app hears
  nothing after two weeks, on purpose. Turning one on asks iOS
  (`requestPermissions`); refused, it stays off and says to turn notifications
  on in iPhone Settings. iOS keeps 64 notifications an app; two weeks of both
  is 28 at most, beside the rest alert's one. A tap on one opens the app where
  it was: the page has no listener for which notification it was, and adding
  one is a store build. `tests/remind.py` stands in for the plugin.

## The log lives in native storage

How and why is in `docs/architecture.md` (*In the iPhone app the log lives in
native storage*). In short: `@capacitor/preferences` (UserDefaults on iOS)
under the same key, `iron-ledger-v1`, with `save()` and `saveError` keeping
their promise that a failed write never looks like a successful one.
`tests/native.py` proves it with a stand-in for Capacitor's bridge.

## Progress photos are files (shell 1.3)

`@capacitor/filesystem` keeps each progress photo as a file,
`mntl-dt-photos/<id>.jpg` under `DATA`, which is the app's Documents folder on
iOS. iOS never clears that folder to make room, unlike website data, and the
phone's own backup includes it. The page calls the plugin's `writeFile`,
`readFile` and `deleteFile` through `Capacitor.nativePromise`, base64 both
ways (no `encoding` option), after `shellHas("Filesystem")`, so a 1.2 shell is
never asked. The plugin brings one native library, `ion-ios-filesystem`
(Foundation only), which Swift Package Manager fetches on the first build. The
why, and how a missing file is handled, are in `docs/progress.md` (*In the
iPhone app, photos are files*). `tests/progress.py` checks it with a stand-in
for the plugin.

## Steps from Apple Health (shell 1.4)

`HealthStepsPlugin.swift` is a plugin of the app's own, not an npm package,
so nothing new is downloaded and nothing third-party touches Health. It is
registered by `MainViewController.swift`, a `CAPBridgeViewController` that
`SceneDelegate.swift` and `Main.storyboard` now make, in
`capacitorDidLoad()`, before the page loads, so `shellHas("HealthSteps")` sees
it from the first line. The page calls it as `HealthSteps`:

- `status()`: `{available, asked}`. Whether this device has Health, and
  whether the question has been put already. Not the answer: iOS never tells
  an app whether reading was allowed.
- `connect()`: iOS's own sheet, read steps and share nothing. After the first
  time iOS answers at once, and the switch lives in Settings → Health → Data
  Access & Devices.
- `days({from, to})`: `{days: {"2026-11-09": 6240, …}}`, each day's total from
  an `HKStatisticsCollectionQuery` (`cumulativeSum`, one day at a time, the
  phone's own midnight), days with no steps left out, at most 400 days.
  A locked phone rejects with `locked`; the page tries again later.

How the page uses it is in `docs/cardio.md` (*Steps from Apple Health*).

**Signing.** `App.entitlements` is set as `CODE_SIGN_ENTITLEMENTS` in both
configurations. Automatic signing (Xcode, and *Build for TestFlight* with its
Admin API key) is expected to turn HealthKit on for the `app.mntldt` App ID
when it makes the profile; shell 1.4 is the first build to need it, so watch
that run. If an upload fails with a profile that lacks
`com.apple.developer.healthkit`, tick **HealthKit** for `app.mntldt` at
developer.apple.com → Certificates, Identifiers & Profiles → Identifiers, and
run the workflow again. App Review for a HealthKit app reads the privacy
policy, which says what is read (`privacy.html`, *Apple Health*).

## Weigh-ins from Apple Health (shell 1.6)

`HealthWeightPlugin.swift`, registered beside HealthSteps in
`MainViewController.swift` and called by the page as `HealthWeight`:
`status()`, `connect()` (read body weight, share nothing) and
`days({from, to})`, the last body weight sample each day as pounds to a tenth
(an `HKSampleQuery` sorted by date, later samples winning). A plugin of its
own, not more methods on HealthSteps, because a call to a method an older
shell lacks is never answered, while `shellHas("HealthWeight")` asks first.
`NSHealthShareUsageDescription` now names weight as well as steps. Same
entitlement, no new one. Being native code and a wider Health permission,
it is a store build (shell 1.6); the page's side ships with b109. How the
page uses it is in `docs/food.md` (*Weigh-ins from Apple Health*).

## The keyboard reset (shell 1.5)

The owner's video (b101, the TestFlight app): with nothing being typed, the
tab bar rode halfway up the screen and slid as the page scrolled, the page
showing under it. The WebView had missed iOS's word that the keyboard went and
kept a keyboard's height (336 points on a 402x874 phone) cut off the foot of
the screen: `visualViewport.height` stayed 538, and the tab bar, at the foot of
the page's viewport, was pushed about by that shorter view. It lasted until
the next keyboard came and went. Nothing in the page can reach the WebView's
idea of the keyboard, so the shell does.

`KeyboardResetPlugin.swift` is a plugin of the app's own, registered beside
`HealthSteps`. The page calls it as `KeyboardReset`:

- `reset()`: posts `UIKeyboardWillHideNotification` and
  `UIKeyboardDidChangeFrameNotification`, the keyboard off the bottom of the
  screen with no animation. These are iOS's own public notifications with its
  own keys, the ones the WebView missed. The WebView takes its keyboard from
  both: with the first alone it updated only at the next scroll, ten seconds
  later in the Simulator; with both, 9 ms after the call.

The page decides when (`docs/ui.md`, *A keyboard the WebView still thinks is
up*): only with nothing on it that takes typing, which is the only time an
iPhone shows the WebView no keyboard. Were it ever wrong, the real keyboard's
next notification would put the WebView right.

**Found in the Simulator.** No way of putting the keyboard away there left it
stuck: Done, *Close*, the home screen and back (once and twice), locking the
phone, Control Center. Posting a keyboard to the WebView with no keyboard on
screen gave the video's picture exactly, and `reset()` took it away. So the cure is checked;
what makes a phone miss the word is not known. Only a phone can show that the
tab bar no longer sticks.

## How an update reaches phones

There are two ways, and neither needs the MacBook.

| What changed | How it ships | Reaches phones |
|---|---|---|
| `mntl-dt.html` (fixes, wording, layout, new screens for logging food and training) | **Live update**: merge to `main`, as for the web app | On the next cold start after the phone has fetched it, usually the same day |
| Anything in the shell: a plugin, a permission, the icon or name, `ios/`, `capacitor.config.json`, `package.json` dependencies | **Store build**: run *Build for TestFlight*, then submit in App Store Connect | TestFlight in about 15 minutes; the App Store after review, usually a day |

### Live updates

Every Pages deploy also publishes `live/manifest.json`
(`tools/make-www.mjs --manifest`, run by `pages.yml`): the BUILD, the shell
version it needs (`minNative`), and every file the app ships with its SHA-256
and its address on Pages. In the app:

1. On opening, and on coming back to it (at most every half hour), the app
   reads the manifest.
2. A newer BUILD made for this phone's shell is downloaded in the background
   by `@capgo/capacitor-updater`. Every file is checked against its hash; a file
   unchanged since the store build is copied out of the app instead of
   downloaded, so usually only the HTML file comes down. A file that fails its
   hash fails the whole download, which is tried again later.
3. The app says *"Update b79 opens next time you start the app"*.
4. At the next **cold start** (after the app was swiped away, or iOS closed
   it), before anything is drawn, the app switches to it. Never while in use,
   not even on coming back from the background, because a reload then would
   lose the rest timer and anything half typed. This is why the plugin's own
   `next()` is never used: it swaps the moment the app goes to the background.
5. The new build starts and tells the plugin it is ready. The header shows its
   number (`b79`) and What's new lists what changed, the same as on the web.
   A build that does not get that far within 10 seconds is rolled back by the
   plugin to the one before, and the app never tries that build again.
   The age check (b79) does not hold this up: the app says it is ready
   while the check is still on screen, since the build has started.

How the app decides is in `mntl-dt.html` (*live updates*), and
`tests/live.py` checks every rule with a stand-in for the plugin and the
manifest.

**Privacy.** The plugin is set to never contact Capgo: `updateUrl`,
`channelUrl` and `statsUrl` are empty in `capacitor.config.json`, so it sends
no statistics and no device ID anywhere. The only requests are the manifest and
the files, from GitHub Pages, the same host as the web app. No log data goes
with them. The privacy policy should still say the app checks GitHub Pages for
updates.

**A bad live update reaches every phone fast.** The rollback only catches a
build that fails to start. A build that starts but has a bug is fixed by
shipping the fix the same way, with a new BUILD. `./verify.sh` gates every
Pages deploy, so it gates every live update too.

### What must go through a store build

Apple allows web code downloaded later only if it does not change the app's
primary purpose or add features that do not fit what was reviewed (App Review
Guideline 2.5.2, and the interpreted-code section of the Apple Developer
Program License Agreement). Fixes and improvements to logging food and
training are within that. These always go through review instead:

- a new plugin or any native code, so any change under `ios/`, to
  `capacitor.config.json`, or to `package.json`'s dependencies
- a new permission (camera, notifications, Health, location)
- the icon, the name, the launch screen
- a new purpose: ads, accounts, payments, anything a reviewer would see as a
  different app

**The shell's version keeps this honest.** Each live update says which shell
it needs (`MARKETING_VERSION` in the Xcode project, the one place the version
is set), and a phone with an older shell ignores it. Phones on the older shell
keep the last build made for them until the store update reaches them.
`tools/shell-version.py` fingerprints the shell, and `tests/live.py` fails if
the shell has changed while the version has not. So after changing the shell:

1. In Xcode, raise **Version** (General tab) for the App target, e.g. 1.0 → 1.1.
   That sets `MARKETING_VERSION` in both configurations. (Or edit both lines of
   `project.pbxproj`.)
2. Record it:
   ```bash
   python tools/shell-version.py --record
   ```
   It refuses a version already recorded with a different shell. If that
   version has never been built for TestFlight, delete its line in
   `ios/shell-versions.json` and record again (shell 1.3 was recorded twice
   this way, before and after its privacy manifest; 1.4 too, after *Build for
   TestFlight* #11 was refused at export, before anything reached App Store
   Connect). Once a version has been built, raise it instead.
3. Commit both, merge, and run *Build for TestFlight*.

### Store builds from GitHub: Build for TestFlight

`.github/workflows/testflight.yml` runs on GitHub's Mac (macOS 26, Xcode 26.6).
Start it from the GitHub app (**Actions → Build for TestFlight → Run
workflow**) or from a terminal:

```bash
gh workflow run testflight.yml
```

- It builds `main` only, and only after `./verify.sh` passes on that commit in
  the same run.
- The version is `MARKETING_VERSION`; the build number is the workflow's run
  number, which only goes up, as App Store Connect requires.
- It signs automatically. Apple keeps the distribution certificate (cloud
  signing), so no certificate or profile is in the repo or its secrets.
- It uploads straight to App Store Connect. The build shows in TestFlight once
  Apple has processed it, usually 5 to 15 minutes. The encryption question is
  already answered by the app (`ITSAppUsesNonExemptEncryption` is NO).

It needs three repository secrets, from one App Store Connect API key with
the **Admin** role (cloud signing needs it):

| Secret | What goes in it |
|---|---|
| `ASC_KEY_ID` | the key's ID, 10 characters |
| `ASC_ISSUER_ID` | the Issuer ID shown above the list of keys |
| `ASC_KEY_P8` | the whole text of the downloaded `AuthKey_<ID>.p8` file, including its BEGIN and END lines |

The workflow writes the key to a temporary file for the length of the build,
never prints it, and deletes it however the job ends. Agents never create or
handle the key; Tommy makes it at App Store Connect → Users and Access →
Integrations → App Store Connect API, and pastes the three values at GitHub →
the repo → Settings → Secrets and variables → Actions.

**A pasted key rarely arrives byte for byte.** The first two uploads (b78)
failed with `Invalid authentication key credential specified
(CryptoKit.CryptoKitASN1Error.invalidPEMDocument)`. That is Apple's tools
refusing the key's *shape*, not the key: GitHub's web form sends line breaks as
CRLF, and an editor can indent the lines, fold them onto one, or turn the
dashes into long ones. A third (b78, run 40786069915) passed all of that and
still failed: Apple's PEM reader wants the body in lines of exactly 64
characters, and a re-wrapped paste has other lengths. So the workflow no longer
repairs the paste; it takes the body alone (whatever the line breaks, spaces or
dashes on the BEGIN/END lines), writes a fresh file with exact BEGIN/END lines
and 64-character lines, and asks `openssl pkey` to read it. It stops with a
plain error, before xcodebuild, if BEGIN/END is missing, a character no key
contains is in the body, or openssl cannot read the result (a character lost or
changed). Most reliable of all is to skip pasting:
`gh secret set ASC_KEY_P8 --repo tommyauld02/iron-ledger < AuthKey_<ID>.p8`.

`.github/workflows/ios-build.yml` also compiles the app, unsigned and with no
secrets, on every pull request that touches the shell, so a change that would
not build is caught before it is merged.

## Running it on your iPhone (Tommy, on the MacBook)

Once, to set up the Mac:

1. Install **Xcode** from the Mac App Store and open it once, letting it
   install its extra components. Then install Node.js 24 from
   https://nodejs.org (the LTS download).
2. In Xcode: **Xcode → Settings → Accounts → +**, choose **Apple ID**, and
   sign in with the Apple ID you enrolled in the Developer Program with. Your
   team shows as *Tommy Auld (Individual)*. This step is yours: agents never
   sign in or handle certificates.
3. On the iPhone: **Settings → Privacy & Security → Developer Mode → On**, and
   restart the phone when it asks. (The switch only appears after the phone
   has been plugged into a Mac running Xcode once — if it is missing, do step
   6 first, then come back.)

Each time you want the current build on the phone:

4. Open **Terminal** and get the code:
   ```bash
   git clone https://github.com/tommyauld02/iron-ledger.git
   cd iron-ledger
   ```
   (Already cloned? `cd iron-ledger` and `git pull` instead.)

   Until pull request #35 is merged, `ios/` exists only on its branch, so
   check that out too (with `git fetch` first in a clone you already had):
   ```bash
   git checkout claude/ios-wrap-native-storage
   ```
   Once it is merged, `main` has everything and this step goes.
5. Install the pieces and copy the app into the shell, then open Xcode:
   ```bash
   npm install
   npm run sync
   npm run open
   ```
6. Plug the iPhone in with a cable and tap **Trust** on the phone if asked.
7. In Xcode, click **App** at the top of the left sidebar, then the **App**
   target, then **Signing & Capabilities**. Tick **Automatically manage
   signing** and choose your team. The Bundle Identifier must read
   `app.mntldt`. Automatic signing registers the `app.mntldt` App ID with
   Apple for you, so there is nothing to create by hand at
   developer.apple.com. Your team (ID `HKA266QX4X`) is committed in the
   project, so Xcode has nothing to write here. If a clone from before that
   shows the project file as modified, discard Xcode's copy before pulling:
   ```bash
   git restore ios/App/App.xcodeproj/project.pbxproj
   ```
8. At the top of the window, pick your iPhone from the device menu (next to
   the ▶ button), then press **▶**. The first build fetches Capacitor itself,
   which takes a few minutes.
9. If the phone says *Untrusted Developer*: **Settings → General → VPN &
   Device Management**, tap your Apple ID, then **Trust**. Press ▶ again.

## What to check on the phone

The suites run the app as a phone, but not as *this* app on *this* phone.
These are the things only the iPhone can answer:

1. It opens to the welcome, with the MNTL D&T icon and name on the home screen.
2. Log a food and a set. Swipe the app away from the app switcher, open it
   again: both are still there.
3. Restart the phone, open the app: still there. This is UserDefaults
   surviving a reboot, which no test on a PC can show.
4. Settings → turn on Dark. The status bar and the tab bar match.
5. Scan a barcode (allow the camera when asked) and read a label from the
   pantry's *+ New*. Both read on the phone with no signal.
6. Backup → *Send a copy*: the share sheet opens with an `mntl-dt-<date>.json`
   file.
7. Ask an agent with a connection: it asks permission, then answers.
8. Type in any box: the keyboard does not cover it, and the page does not
   zoom.
9. Gym → Start the rest timer → pick *1:00*, allow notifications, lock the phone
   and put it in a pocket: it buzzes and shows *Rest is up: 1:00* on the lock
   screen. Again with the app open: one buzz and the notice, no banner.
10. Log a food and a set, delete one: you feel a tap, then a stronger one.
11. Hold the icon. Each of the four quick actions lands in the right place, from
    a closed app and from one already running.
12. Progress → *New check-in* → *Take photo*, then *Save*. (iOS shows the
    camera's words only when it first asks; a phone that already allowed the
    camera for barcodes is not asked again.) Change day to an earlier one and
    use *Choose one* (no permission is asked). Swipe the app away, open it:
    both photos show. Restart the phone: still there.
13. Settings → You → the cardio goal counts Steps. Cardio → *Connect Apple
    Health*: iOS asks to read Steps only. Allow it. Today's steps match the
    Health app's, and earlier days fill in. Walk a little, swipe the app away
    and open it: the number has grown. Type a different number for today:
    it stays, and the box offers Apple Health's back.

Anything that looks wrong: a screenshot and the build number from the
header (`b77`) is enough to start from.
