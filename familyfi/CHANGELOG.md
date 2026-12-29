# Changelog

## 2.4.2

### 2.4.2

FamilyFi now speaks German, French, Spanish and Italian. It goes with the FamilyFi app 2.4.2 and FamilyFi Me 1.4.2.

- **Languages.** The web app follows your browser's language, and the FamilyFi app and FamilyFi Me follow the phone's. That includes alerts, widgets, the watches and Siri. If your browser or phone is set to one of these languages, FamilyFi switches to it after the update. In any other language it shows English, as before.
- **Corrections.** **Help improve translations** in Settings shows how to send a better translation.
- **24-hour clock.** Times follow your region or your phone's clock setting, so 8 PM shows as 20:00 where that is the custom.
- **Wording for children.** FamilyFi Me now says "blocked" when a parent pauses something. A parent's own buttons still say "pause".
- **Covered apps.** On an iPhone or iPad, the screen over a blocked app has a larger picture, a button that is easier to read, and a navy background in light and dark mode.
- **Longer text.** Asks on the iPhone and lines on the watches have room for longer text, so a time no longer gets cut off.

Update the FamilyFi app and FamilyFi Me to see their part of this.

How FamilyFi writes policies to the gateway hasn't changed since 2.4.0.

### 2.4.1

Your phone now plays a sound when your child asks for more time, and FamilyFi Me plays one when you answer. This release changes the apps. FamilyFi at home works as it did in 2.4.0, and goes with the FamilyFi app 2.4.1 and FamilyFi Me 1.4.1.

- **Alert sounds.** The FamilyFi app plays a short sound when your child asks for more time. FamilyFi Me plays a happy sound for a yes and a soft one for a no. Turn them off under **Sound** on **More → Alerts** in the FamilyFi app, or on **Alerts** in FamilyFi Me's About. On silent, the alert still shows, without the sound. On an iPhone, the alert settings in iOS Settings open the app's Alerts page. On Android, asks and answers each get their own notification channel with their own sound.
- **Covered apps on iPad.** In light mode, the screen covering a blocked app on an iPad was pale and hard to read. It is navy again.

Update the FamilyFi app to 2.4.1 and FamilyFi Me to 1.4.1 to hear the sounds. FamilyFi at home doesn't need anything new for them.

How FamilyFi writes policies to the gateway hasn't changed since 2.4.0.

If this is your first update to 2.4, here is everything 2.4 brings:

Your TV can now ask you to unblock it, and you can choose which apps your child uses on their iPhone or iPad. FamilyFi 2.4 brings everything from the 2.3 pre-releases, and goes with the FamilyFi app 2.4 and FamilyFi Me 1.4.

### Updating from 2.2

Everything you've set up comes across: groups, rules, pauses, devices, logins, and every paired device, agent and Home Assistant. Nobody needs to pair again.

- **The FamilyFi app.** Update it to 2.4 first. FamilyFi 2.4 asks an older FamilyFi app to update before it shows your household. FamilyFi Me from 1.0, the watches and Home Assistant keep working as they are.
- **Port 7003.** Phones and TVs use it to reach FamilyFi on your home Wi-Fi, also while they are blocked. If Checkup says devices can't reach FamilyFi through In-home access, follow its link. Add `- "7003:7003"` under the app's `ports:` in `docker-compose.yml`, then run `docker compose up -d`.
- **Unassigned devices.** A device in no group, with no name you gave it, now leaves **Devices** after a day unseen. It used to stay 30 days. Name it or put it in a group to keep it.

### New

- **FamilyFi Me on a TV.** Your TV can ask you to unblock it. FamilyFi Me runs on Apple TV and Android TV. Pair it from **Pair FamilyFi Me** with **Pair a TV**, enter the code the TV shows, and choose its Things group. It connects the way your phones do, at home or through remote access. When the TV is blocked, it asks for how long it needs. You answer from your phone, and the TV shows your answer.
- **Screen Time (beta).** You choose which apps your child can use on their iPhone or iPad. In the FamilyFi app on an iPhone or iPad, open your child's page and make a profile with Apple's app picker. It can block the apps you choose, or allow only them, and it follows the rules you pick. FamilyFi Me applies it while one of those rules is on, at home and away. Apps you mark **Always allowed** stay on. Screen Time profiles are a beta. Tell us how they work for your family, and what's missing, by [opening an issue](https://github.com/nickberardi/familyfi/issues/new/choose).
- **Ask from a covered app.** When an app is covered on your child's iPhone, **Ask** opens FamilyFi Me with a length to choose.

### Improved

- **Limited.** A card reads **Limited** while a rule other than its Block button's blocks, such as Homework. You see it before you open the card.
- **Connection.** When FamilyFi can't be reached, the apps' tabs say what the device is trying, and **More → Connection** shows each way it can reach home. FamilyFi Me has the same page, in About.
- **Watch.** You can choose a watch's groups again. **More → Watch** lists your watches, with a page for each to choose and order its groups.
- **Answers on Android.** Your child's Android phone gets a notification when you answer their ask.
- **Checkup.** It tells you when port 7003 isn't open, and links to the fix.
- **Category sheets.** Each one asks a question and lists its choices, as Block and Pause do.
- **Devices.** A paired TV shows on its network device and goes into its Things group. Home Assistant running FamilyFi as an app shows on the computer FamilyFi runs on.
- **Connect an agent.** It asks where the agent runs, an AI assistant or a home computer, and gives each its own steps.
- **Answers and More time.** When two parents answer the same ask or add time at once, the first one counts and the other is told. A change the gateway refused keeps its error until a newer change goes through.
- **Fewer reads.** The apps and watches reuse what hasn't changed, and **Sync** lists only the passes that changed something.
- **In-home access.** Saving its address works every time, and AI assistants say why they can't connect. Both are also in 2.2.7.
- **Search.** Searching for an app or category from a rule works again, also in 2.2.6. Thank you to @twolf218, who tracked down the cause.
- **Add a rule.** It is the one way to add to a group's schedule. The second button that did the same thing is gone.

Update the FamilyFi app to 2.4 and FamilyFi Me to 1.4 to see all of this.

### On your gateway

How FamilyFi writes policies to the gateway hasn't changed since 2.2.

[FamilyFi 2.4.2 on GitHub](https://github.com/nickberardi/familyfi/releases/tag/v2.4.2)

## 2.4.0

Your TV can now ask you to unblock it, and you can choose which apps your child uses on their iPhone or iPad. FamilyFi 2.4 brings everything from the 2.3 pre-releases, and goes with the FamilyFi app 2.4 and FamilyFi Me 1.4.

### Updating from 2.2

Everything you've set up comes across: groups, rules, pauses, devices, logins, and every paired device, agent and Home Assistant. Nobody needs to pair again.

- **The FamilyFi app.** Update it to 2.4 first. FamilyFi 2.4 asks an older FamilyFi app to update before it shows your household. FamilyFi Me from 1.0, the watches and Home Assistant keep working as they are.
- **Port 7003.** Phones and TVs use it to reach FamilyFi on your home Wi-Fi, also while they are blocked. If Checkup says devices can't reach FamilyFi through In-home access, follow its link. Add `- "7003:7003"` under the app's `ports:` in `docker-compose.yml`, then run `docker compose up -d`.
- **Unassigned devices.** A device in no group, with no name you gave it, now leaves **Devices** after a day unseen. It used to stay 30 days. Name it or put it in a group to keep it.

### New

- **FamilyFi Me on a TV.** Your TV can ask you to unblock it. FamilyFi Me runs on Apple TV and Android TV. Pair it from **Pair FamilyFi Me** with **Pair a TV**, enter the code the TV shows, and choose its Things group. It connects the way your phones do, at home or through remote access. When the TV is blocked, it asks for how long it needs. You answer from your phone, and the TV shows your answer.
- **Screen Time (beta).** You choose which apps your child can use on their iPhone or iPad. In the FamilyFi app on an iPhone or iPad, open your child's page and make a profile with Apple's app picker. It can block the apps you choose, or allow only them, and it follows the rules you pick. FamilyFi Me applies it while one of those rules is on, at home and away. Apps you mark **Always allowed** stay on. Screen Time profiles are a beta. Tell us how they work for your family, and what's missing, by [opening an issue](https://github.com/nickberardi/familyfi/issues/new/choose).
- **Ask from a covered app.** When an app is covered on your child's iPhone, **Ask** opens FamilyFi Me with a length to choose.

### Improved

- **Limited.** A card reads **Limited** while a rule other than its Block button's blocks, such as Homework. You see it before you open the card.
- **Connection.** When FamilyFi can't be reached, the apps' tabs say what the device is trying, and **More → Connection** shows each way it can reach home. FamilyFi Me has the same page, in About.
- **Watch.** You can choose a watch's groups again. **More → Watch** lists your watches, with a page for each to choose and order its groups.
- **Answers on Android.** Your child's Android phone gets a notification when you answer their ask.
- **Checkup.** It tells you when port 7003 isn't open, and links to the fix.
- **Category sheets.** Each one asks a question and lists its choices, as Block and Pause do.
- **Devices.** A paired TV shows on its network device and goes into its Things group. Home Assistant running FamilyFi as an app shows on the computer FamilyFi runs on.
- **Connect an agent.** It asks where the agent runs, an AI assistant or a home computer, and gives each its own steps.
- **Answers and More time.** When two parents answer the same ask or add time at once, the first one counts and the other is told. A change the gateway refused keeps its error until a newer change goes through.
- **Fewer reads.** The apps and watches reuse what hasn't changed, and **Sync** lists only the passes that changed something.
- **In-home access.** Saving its address works every time, and AI assistants say why they can't connect. Both are also in 2.2.7.
- **Search.** Searching for an app or category from a rule works again, also in 2.2.6. Thank you to @twolf218, who tracked down the cause.
- **Add a rule.** It is the one way to add to a group's schedule. The second button that did the same thing is gone.

Update the FamilyFi app to 2.4 and FamilyFi Me to 1.4 to see all of this.

### On your gateway

How FamilyFi writes policies to the gateway hasn't changed since 2.2.

[FamilyFi 2.4.0 on GitHub](https://github.com/nickberardi/familyfi/releases/tag/v2.4.0)

## 2.2.7

### 2.2.7

- **Connecting an AI assistant says what went wrong.** When FamilyFi's MCP server on a computer at home couldn't reach FamilyFi, the assistant was told only "fetch failed" and could guess wrong about why. It now hears the real reason, and on a Mac whether Local Network permission is the cause. It also says whether the pairing code was used, so you know if you need a new one, and it tells you when the copy on your computer is older than FamilyFi and how to update it.
- **Saving the home network address no longer fails now and then.** About one save in 500 failed with an error because of how FamilyFi wrote its home certificate. It always works now.

These fixes change only the FamilyFi server. The apps need no update for them.

### 2.2.6

- **Searching for an app or category works again.** When you made a rule and searched for an app or category, some gateways answered with an error, because the gateway refuses a search for a plain word. FamilyFi now searches the gateway's list of apps and categories itself, so anything your gateway can block can be found. Thank you to @twolf218, who reported it, tracked down the cause on their own gateway and offered to test the fix. Reports like that make FamilyFi better for every household.

This fix changes only the FamilyFi server. The apps need no update for it, and nothing about how FamilyFi writes policies to the gateway has changed.

If this is your first update to 2.2, here is everything 2.2 brings:

---

FamilyFi 2.2 is the first full release since 2.0. It carries everything from the 2.1 and 2.2 pre-releases. Update the FamilyFi app to 2.2 and FamilyFi Me to 1.2 at the same time to see all of it; older apps keep working until you do.

### Updating from 2.0

Everything you've set up comes across: groups, rules, pauses, devices, logins, and every paired phone, Watch, FamilyFi Me phone and agent. Nobody needs to pair again.

- **Docker: add port 7003.** Installing the update from FamilyFi keeps your old Compose file, which doesn't publish the new home port. Phones use it to pair at home and to find FamilyFi on your home Wi-Fi. Take the new `docker-compose.yml`, or add `- "7003:7003"` under the app's `ports:`, then run `docker compose up -d`. Until you do, phones keep reaching home the way they do now.
- **A phone that can't reach home re-pairs once.** If a phone stopped reaching FamilyFi before this update, for example after a Quick tunnel's address changed, pair it again one time. From now on, phones find a new address on their own.
- **Setup shows once.** FamilyFi opens on a new Setup page that lists what's left to set up. Most steps are already ticked. Skip any you don't want and FamilyFi opens on Family again.
- **The lookup service is on.** Settings → Household → **Let devices find this home through FamilyFi's lookup service** lets phones find a new Remote access address without pairing again. FamilyFi sends it only the address Remote access publishes, signed. Turn it off there if you'd rather not.
- **AI assistants can come in through Remote access.** Remote access for AI assistants on Pair Agent starts on **Same as devices**. An assistant still needs a Connect an agent code made at home to get in. Turn it **Off** there if you won't use it.
- **A rule that blocks Video now blocks Peacock too.** See Block websites a category misses, below.

### New

- **More than one house.** Each house runs its own FamilyFi. The FamilyFi app, its Watch and FamilyFi Me keep a sign-in at each house and follow the one they're at, by its area and then its Wi-Fi name. Settings fills in each house's area from where the UniFi console's map puts it.
- **Pair at home, and find home again.** Phones pair on your home Wi-Fi through FamilyFi's home port, 7003, with no remote access needed. When your Remote access address changes, phones and FamilyFi Me find the new one through FamilyFi's lookup service instead of pairing again.
- **Setup.** After first-time setup, a Setup page lists what's left: the gateway's time zone, devices in groups, private Wi-Fi addresses, recommended protection, a login of your own and a paired phone. First-time setup now makes the login you'll use, so you can pair a phone straight away.
- **Ask for a length.** Your child can ask in FamilyFi Me to be unblocked or unpaused for 30 minutes, an hour or another length. A yes to a paused group gives it a break: it is unblocked until then and blocks again after.
- **Heads-up before blocks.** FamilyFi Me warns your child before a block starts or ends, with a countdown. How early is a household setting.
- **Watches.** FamilyFi Me sets up its own Apple Watch. Your watch shows what changes next across the family on its face, in the Smart Stack and on a Wear OS Tile.
- **Block websites a category misses.** On Categories, Video, Social, Gaming, VPN and Messaging list their websites with a Block column. Turn a website on and every rule that blocks the category blocks it too, at the same times. Video's peacocktv.com starts on. Add a website of your own and turn it on the same way.
- **AI assistants.** Pair Agent connects Claude, ChatGPT and other assistants, through FamilyFi's MCP server on a computer at home or through remote access. An address on your own domain, or one behind Cloudflare Access, keeps assistants apart from your phones. An assistant can be Rules only or Read only.
- **Home Assistant.** Connect Home Assistant from Pair Device. It blocks and unblocks each group, shows each group as its card does, answers asks for more time and installs FamilyFi updates. FamilyFi can also run inside Home Assistant as an app.
- **More phone alerts.** Your phone can be told when a rule FamilyFi made was changed in UniFi, when Checkup finds a new problem, and when a FamilyFi update is ready or installed. Your child's phone is told when you answer their ask.
- **Assign many devices at once.** Devices → Unassigned suggests groups from device names, lets you tick several devices and put them in a group together, lists the newest first, and lets you name a device in FamilyFi.
- **FamilyFi Me knows its phone.** FamilyFi sees which device on your network a paired app runs on when it calls from home Wi-Fi. When it can't tell, Checkup links to a sheet where you choose it. Your child's phone stays in their group, and Checkup flags a phone their rules don't reach.

### Improved

- **Blocked means one thing everywhere.** A group is Blocked when it is in the state its Block button puts it in, so TV reads Blocked while its Streaming TV rule blocks it. Control Center, Quick Settings, Siri and Home Assistant say the same as the card.
- **Rules by their own names.** Cards, sheets and Home Assistant call every rule by the name you gave it.
- **Asks for more time stand out.** Your child's ask arrives on a navy card, and you can answer it from the alert.
- **Checkup remembers what you dismissed.** A dismissed finding stays dismissed while it names nothing new, such as a speaker going to sleep and waking again.
- **Time zone from UniFi.** Settings offers the UniFi console's own time zone when it differs from FamilyFi's.
- **Clearer gateway errors.** A failed connection test or sync says what to fix, and a console with several sites offers them by name. FamilyFi needs UniFi Network 10.4.57 or later.
- **The FamilyFi computer stays online.** FamilyFi never blocks the computer it runs on. No rule or quarantine includes it, and no group can hold it.
- **Pairing pages.** Pair Device, Pair FamilyFi Me and Pair Agent have their own place in the sidebar, filter paired devices by family member and access, and say why Pair is off when devices can't reach FamilyFi yet.
- Phones on your home Wi-Fi try the home route first, and a Watch tries the next route when a tunnel can't reach FamilyFi.
- Plainer words in alerts, setup and messages, and dependency updates.

### On your gateway

A rule that blocks a category writes one more policy beside each category policy while that category has a website turned on, named with " (websites)". Nothing else in 2.2 changes how FamilyFi writes policies to the gateway.

[FamilyFi 2.2.7 on GitHub](https://github.com/nickberardi/familyfi/releases/tag/v2.2.7)

## 2.2.6

### 2.2.6

- **Searching for an app or category works again.** When you made a rule and searched for an app or category, some gateways answered with an error, because the gateway refuses a search for a plain word. FamilyFi now searches the gateway's list of apps and categories itself, so anything your gateway can block can be found. Thank you to @twolf218, who reported it, tracked down the cause on their own gateway and offered to test the fix. Reports like that make FamilyFi better for every household.

This fix changes only the FamilyFi server. The apps need no update for it, and nothing about how FamilyFi writes policies to the gateway has changed.

If this is your first update to 2.2, here is everything 2.2 brings:

---

FamilyFi 2.2 is the first full release since 2.0. It carries everything from the 2.1 and 2.2 pre-releases. Update the FamilyFi app to 2.2 and FamilyFi Me to 1.2 at the same time to see all of it; older apps keep working until you do.

### Updating from 2.0

Everything you've set up comes across: groups, rules, pauses, devices, logins, and every paired phone, Watch, FamilyFi Me phone and agent. Nobody needs to pair again.

- **Docker: add port 7003.** Installing the update from FamilyFi keeps your old Compose file, which doesn't publish the new home port. Phones use it to pair at home and to find FamilyFi on your home Wi-Fi. Take the new `docker-compose.yml`, or add `- "7003:7003"` under the app's `ports:`, then run `docker compose up -d`. Until you do, phones keep reaching home the way they do now.
- **A phone that can't reach home re-pairs once.** If a phone stopped reaching FamilyFi before this update, for example after a Quick tunnel's address changed, pair it again one time. From now on, phones find a new address on their own.
- **Setup shows once.** FamilyFi opens on a new Setup page that lists what's left to set up. Most steps are already ticked. Skip any you don't want and FamilyFi opens on Family again.
- **The lookup service is on.** Settings → Household → **Let devices find this home through FamilyFi's lookup service** lets phones find a new Remote access address without pairing again. FamilyFi sends it only the address Remote access publishes, signed. Turn it off there if you'd rather not.
- **AI assistants can come in through Remote access.** Remote access for AI assistants on Pair Agent starts on **Same as devices**. An assistant still needs a Connect an agent code made at home to get in. Turn it **Off** there if you won't use it.
- **A rule that blocks Video now blocks Peacock too.** See Block websites a category misses, below.

### New

- **More than one house.** Each house runs its own FamilyFi. The FamilyFi app, its Watch and FamilyFi Me keep a sign-in at each house and follow the one they're at, by its area and then its Wi-Fi name. Settings fills in each house's area from where the UniFi console's map puts it.
- **Pair at home, and find home again.** Phones pair on your home Wi-Fi through FamilyFi's home port, 7003, with no remote access needed. When your Remote access address changes, phones and FamilyFi Me find the new one through FamilyFi's lookup service instead of pairing again.
- **Setup.** After first-time setup, a Setup page lists what's left: the gateway's time zone, devices in groups, private Wi-Fi addresses, recommended protection, a login of your own and a paired phone. First-time setup now makes the login you'll use, so you can pair a phone straight away.
- **Ask for a length.** Your child can ask in FamilyFi Me to be unblocked or unpaused for 30 minutes, an hour or another length. A yes to a paused group gives it a break: it is unblocked until then and blocks again after.
- **Heads-up before blocks.** FamilyFi Me warns your child before a block starts or ends, with a countdown. How early is a household setting.
- **Watches.** FamilyFi Me sets up its own Apple Watch. Your watch shows what changes next across the family on its face, in the Smart Stack and on a Wear OS Tile.
- **Block websites a category misses.** On Categories, Video, Social, Gaming, VPN and Messaging list their websites with a Block column. Turn a website on and every rule that blocks the category blocks it too, at the same times. Video's peacocktv.com starts on. Add a website of your own and turn it on the same way.
- **AI assistants.** Pair Agent connects Claude, ChatGPT and other assistants, through FamilyFi's MCP server on a computer at home or through remote access. An address on your own domain, or one behind Cloudflare Access, keeps assistants apart from your phones. An assistant can be Rules only or Read only.
- **Home Assistant.** Connect Home Assistant from Pair Device. It blocks and unblocks each group, shows each group as its card does, answers asks for more time and installs FamilyFi updates. FamilyFi can also run inside Home Assistant as an app.
- **More phone alerts.** Your phone can be told when a rule FamilyFi made was changed in UniFi, when Checkup finds a new problem, and when a FamilyFi update is ready or installed. Your child's phone is told when you answer their ask.
- **Assign many devices at once.** Devices → Unassigned suggests groups from device names, lets you tick several devices and put them in a group together, lists the newest first, and lets you name a device in FamilyFi.
- **FamilyFi Me knows its phone.** FamilyFi sees which device on your network a paired app runs on when it calls from home Wi-Fi. When it can't tell, Checkup links to a sheet where you choose it. Your child's phone stays in their group, and Checkup flags a phone their rules don't reach.

### Improved

- **Blocked means one thing everywhere.** A group is Blocked when it is in the state its Block button puts it in, so TV reads Blocked while its Streaming TV rule blocks it. Control Center, Quick Settings, Siri and Home Assistant say the same as the card.
- **Rules by their own names.** Cards, sheets and Home Assistant call every rule by the name you gave it.
- **Asks for more time stand out.** Your child's ask arrives on a navy card, and you can answer it from the alert.
- **Checkup remembers what you dismissed.** A dismissed finding stays dismissed while it names nothing new, such as a speaker going to sleep and waking again.
- **Time zone from UniFi.** Settings offers the UniFi console's own time zone when it differs from FamilyFi's.
- **Clearer gateway errors.** A failed connection test or sync says what to fix, and a console with several sites offers them by name. FamilyFi needs UniFi Network 10.4.57 or later.
- **The FamilyFi computer stays online.** FamilyFi never blocks the computer it runs on. No rule or quarantine includes it, and no group can hold it.
- **Pairing pages.** Pair Device, Pair FamilyFi Me and Pair Agent have their own place in the sidebar, filter paired devices by family member and access, and say why Pair is off when devices can't reach FamilyFi yet.
- Phones on your home Wi-Fi try the home route first, and a Watch tries the next route when a tunnel can't reach FamilyFi.
- Plainer words in alerts, setup and messages, and dependency updates.

### On your gateway

A rule that blocks a category writes one more policy beside each category policy while that category has a website turned on, named with " (websites)". Nothing else in 2.2 changes how FamilyFi writes policies to the gateway.

[FamilyFi 2.2.6 on GitHub](https://github.com/nickberardi/familyfi/releases/tag/v2.2.6)

## 2.2.5

FamilyFi 2.2 is the first full release since 2.0. It carries everything from the 2.1 and 2.2 pre-releases. Update the FamilyFi app to 2.2 and FamilyFi Me to 1.2 at the same time to see all of it; older apps keep working until you do.

### Updating from 2.0

Everything you've set up comes across: groups, rules, pauses, devices, logins, and every paired phone, Watch, FamilyFi Me phone and agent. Nobody needs to pair again.

- **Docker: add port 7003.** Installing the update from FamilyFi keeps your old Compose file, which doesn't publish the new home port. Phones use it to pair at home and to find FamilyFi on your home Wi-Fi. Take the new `docker-compose.yml`, or add `- "7003:7003"` under the app's `ports:`, then run `docker compose up -d`. Until you do, phones keep reaching home the way they do now.
- **A phone that can't reach home re-pairs once.** If a phone stopped reaching FamilyFi before this update, for example after a Quick tunnel's address changed, pair it again one time. From now on, phones find a new address on their own.
- **Setup shows once.** FamilyFi opens on a new Setup page that lists what's left to set up. Most steps are already ticked. Skip any you don't want and FamilyFi opens on Family again.
- **The lookup service is on.** Settings → Household → **Let devices find this home through FamilyFi's lookup service** lets phones find a new Remote access address without pairing again. FamilyFi sends it only the address Remote access publishes, signed. Turn it off there if you'd rather not.
- **AI assistants can come in through Remote access.** Remote access for AI assistants on Pair Agent starts on **Same as devices**. An assistant still needs a Connect an agent code made at home to get in. Turn it **Off** there if you won't use it.
- **A rule that blocks Video now blocks Peacock too.** See Block websites a category misses, below.

### New

- **More than one house.** Each house runs its own FamilyFi. The FamilyFi app, its Watch and FamilyFi Me keep a sign-in at each house and follow the one they're at, by its area and then its Wi-Fi name. Settings fills in each house's area from where the UniFi console's map puts it.
- **Pair at home, and find home again.** Phones pair on your home Wi-Fi through FamilyFi's home port, 7003, with no remote access needed. When your Remote access address changes, phones and FamilyFi Me find the new one through FamilyFi's lookup service instead of pairing again.
- **Setup.** After first-time setup, a Setup page lists what's left: the gateway's time zone, devices in groups, private Wi-Fi addresses, recommended protection, a login of your own and a paired phone. First-time setup now makes the login you'll use, so you can pair a phone straight away.
- **Ask for a length.** Your child can ask in FamilyFi Me to be unblocked or unpaused for 30 minutes, an hour or another length. A yes to a paused group gives it a break: it is unblocked until then and blocks again after.
- **Heads-up before blocks.** FamilyFi Me warns your child before a block starts or ends, with a countdown. How early is a household setting.
- **Watches.** FamilyFi Me sets up its own Apple Watch. Your watch shows what changes next across the family on its face, in the Smart Stack and on a Wear OS Tile.
- **Block websites a category misses.** On Categories, Video, Social, Gaming, VPN and Messaging list their websites with a Block column. Turn a website on and every rule that blocks the category blocks it too, at the same times. Video's peacocktv.com starts on. Add a website of your own and turn it on the same way.
- **AI assistants.** Pair Agent connects Claude, ChatGPT and other assistants, through FamilyFi's MCP server on a computer at home or through remote access. An address on your own domain, or one behind Cloudflare Access, keeps assistants apart from your phones. An assistant can be Rules only or Read only.
- **Home Assistant.** Connect Home Assistant from Pair Device. It blocks and unblocks each group, shows each group as its card does, answers asks for more time and installs FamilyFi updates. FamilyFi can also run inside Home Assistant as an app.
- **More phone alerts.** Your phone can be told when a rule FamilyFi made was changed in UniFi, when Checkup finds a new problem, and when a FamilyFi update is ready or installed. Your child's phone is told when you answer their ask.
- **Assign many devices at once.** Devices → Unassigned suggests groups from device names, lets you tick several devices and put them in a group together, lists the newest first, and lets you name a device in FamilyFi.
- **FamilyFi Me knows its phone.** FamilyFi sees which device on your network a paired app runs on when it calls from home Wi-Fi. When it can't tell, Checkup links to a sheet where you choose it. Your child's phone stays in their group, and Checkup flags a phone their rules don't reach.

### Improved

- **Blocked means one thing everywhere.** A group is Blocked when it is in the state its Block button puts it in, so TV reads Blocked while its Streaming TV rule blocks it. Control Center, Quick Settings, Siri and Home Assistant say the same as the card.
- **Rules by their own names.** Cards, sheets and Home Assistant call every rule by the name you gave it.
- **Asks for more time stand out.** Your child's ask arrives on a navy card, and you can answer it from the alert.
- **Checkup remembers what you dismissed.** A dismissed finding stays dismissed while it names nothing new, such as a speaker going to sleep and waking again.
- **Time zone from UniFi.** Settings offers the UniFi console's own time zone when it differs from FamilyFi's.
- **Clearer gateway errors.** A failed connection test or sync says what to fix, and a console with several sites offers them by name. FamilyFi needs UniFi Network 10.4.57 or later.
- **The FamilyFi computer stays online.** FamilyFi never blocks the computer it runs on. No rule or quarantine includes it, and no group can hold it.
- **Pairing pages.** Pair Device, Pair FamilyFi Me and Pair Agent have their own place in the sidebar, filter paired devices by family member and access, and say why Pair is off when devices can't reach FamilyFi yet.
- Phones on your home Wi-Fi try the home route first, and a Watch tries the next route when a tunnel can't reach FamilyFi.
- Plainer words in alerts, setup and messages, and dependency updates.

### On your gateway

A rule that blocks a category writes one more policy beside each category policy while that category has a website turned on, named with " (websites)". Nothing else in 2.2 changes how FamilyFi writes policies to the gateway.

[FamilyFi 2.2.5 on GitHub](https://github.com/nickberardi/familyfi/releases/tag/v2.2.5)
