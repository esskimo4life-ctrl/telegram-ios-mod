#!/usr/bin/env python3
"""iOS-style patch for the Telegram Android source (DrKLO/Telegram).

Every step is soft-fail: if a pattern is not found the step is reported
and skipped, so the build still runs. The report is written to --report.
"""
import argparse
import json
import os
import re
import sys
from xml.sax.saxutils import escape

SKIP_DIRS = {".git", "build", ".gradle", "node_modules"}
REPORT = []


def log(msg):
    print(msg)
    REPORT.append(msg)


def walk(root):
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        for f in files:
            yield os.path.join(d, f)


def find(root, name):
    return [p for p in walk(root) if os.path.basename(p) == name]


def rd(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def wr(p, s):
    with open(p, "w", encoding="utf-8") as f:
        f.write(s)


# iOS system palette (approximation of the iOS Telegram "Day" look)
IOS = {
    "key_windowBackgroundGray": 0xFFF2F2F7,
    "key_actionBarDefault": 0xFFF9F9F9,
    "key_actionBarDefaultTitle": 0xFF000000,
    "key_actionBarDefaultSubtitle": 0xFF8E8E93,
    "key_actionBarDefaultIcon": 0xFF007AFF,
    "key_actionBarDefaultSelector": 0x1F000000,
    "key_actionBarDefaultSearch": 0xFF000000,
    "key_actionBarDefaultSearchPlaceholder": 0xFF8E8E93,
    "key_divider": 0xFFC8C7CC,
    "key_windowBackgroundWhiteBlueText": 0xFF007AFF,
    "key_windowBackgroundWhiteBlueText2": 0xFF007AFF,
    "key_windowBackgroundWhiteBlueText4": 0xFF007AFF,
    "key_windowBackgroundWhiteBlueHeader": 0xFF007AFF,
    "key_windowBackgroundWhiteBlueIcon": 0xFF007AFF,
    "key_windowBackgroundWhiteGrayText": 0xFF8E8E93,
    "key_windowBackgroundWhiteGrayText2": 0xFF8E8E93,
    "key_windowBackgroundWhiteLinkText": 0xFF007AFF,
    "key_chats_name": 0xFF000000,
    "key_chats_message": 0xFF8E8E93,
    "key_chats_date": 0xFF8E8E93,
    "key_chats_unreadCounter": 0xFF007AFF,
    "key_chats_unreadCounterText": 0xFFFFFFFF,
    "key_chats_unreadCounterMuted": 0xFFB6B6BB,
    "key_chats_verifiedBackground": 0xFF007AFF,
    "key_chats_sentCheck": 0xFF007AFF,
    "key_chats_sentReadCheck": 0xFF007AFF,
    "key_chat_inBubble": 0xFFFFFFFF,
    "key_chat_inBubbleSelected": 0xFFE5E5EA,
    "key_chat_outBubble": 0xFF007AFF,
    "key_chat_outBubbleSelected": 0xFF0A6EE0,
    "key_chat_outBubbleGradient1": 0xFF007AFF,
    "key_chat_outBubbleGradient2": 0xFF007AFF,
    "key_chat_outBubbleGradient3": 0xFF007AFF,
    "key_chat_messageTextIn": 0xFF000000,
    "key_chat_messageTextOut": 0xFFFFFFFF,
    "key_chat_messageLinkIn": 0xFF007AFF,
    "key_chat_messageLinkOut": 0xFFFFFFFF,
    "key_chat_inTimeText": 0xFF8E8E93,
    "key_chat_outTimeText": 0xCCFFFFFF,
    "key_chat_outSentCheck": 0xFFFFFFFF,
    "key_chat_outSentCheckRead": 0xFFFFFFFF,
    "key_chat_outSentClock": 0xFFFFFFFF,
    "key_chat_messagePanelBackground": 0xFFF7F7F7,
    "key_chat_messagePanelText": 0xFF000000,
    "key_chat_messagePanelHint": 0xFF8E8E93,
    "key_chat_messagePanelSend": 0xFF007AFF,
    "key_chat_messagePanelIcons": 0xFF8E8E93,
    "key_switchTrackBlueChecked": 0xFF34C759,
    "key_switchTrackChecked": 0xFF34C759,
    "key_switchTrackBlue": 0xFFE9E9EA,
    "key_switchTrackBlueThumb": 0xFFFFFFFF,
    "key_switchTrackBlueThumbChecked": 0xFFFFFFFF,
}


def patch_colors(root):
    # At the pinned Telegram revision the defaults live in ThemeColors.java,
    # not the unrelated widget demo or the Theme.java facade.
    path = os.path.join(root, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ActionBar", "ThemeColors.java")
    source = rd(path)
    palette = dict(IOS)
    palette.update({
        "key_glass_tabSelected": 0xFF0088FF,
        "key_glass_tabSelectedText": 0xFF0088FF,
        "key_glass_tabUnselected": 0xFF8E8E93,
        "key_chat_messagePanelCursor": 0xFF0088FF,
        "key_player_actionBarTitle": 0xFF121215,
        "key_player_actionBarSubtitle": 0xFF8E8E93,
        "key_player_button": 0xFF141416,
        "key_player_buttonActive": 0xFF0088FF,
        "key_player_time": 0xFF8E8E93,
        "key_player_progress": 0xFF0088FF,
        "key_player_progressBackground": 0xFFE5E5EA,
        "key_chat_outSentCheckSelected": 0xFFFFFFFF,
        "key_chat_outSentCheckReadSelected": 0xFFFFFFFF,
        "key_chat_outReplyNameText": 0xFFFFFFFF,
        "key_chat_outReplyMessageText": 0xFFFFFFFF,
        "key_chat_outReplyLine": 0xFFFFFFFF,
        "key_dialogSwipeRemove": 0xFFFF3B30,
    })
    # Optional outgoing gradients are not present in upstream defaults. Keep
    # that choice so user-defined chat colors and wallpaper remain configurable.
    found = set()
    def recolor(match):
        key = match.group(2)
        if key not in palette:
            return match.group(0)
        found.add(key)
        return match.group(1) + f"0x{palette[key]:08X};"
    updated = re.sub(r"(defaultColors\[(key_\w+)\]\s*=\s*)[^;\n]+;", recolor, source)
    essential = {"key_chats_name", "key_chat_outBubble", "key_chat_messageTextOut", "key_glass_tabSelected", "key_player_button"}
    missing = essential - found
    if missing:
        raise SystemExit("iOS default palette no longer matches pinned Telegram: " + ", ".join(sorted(missing)))
    wr(path, updated)
    log(f"COLORS: applied {len(found)} iOS defaults in ThemeColors.java")


def patch_buildvars(root, api_id, api_hash):
    files = find(root, "BuildVars.java")
    if not files:
        log("KEYS: BuildVars.java not found, skipped")
        return
    s = rd(files[0])
    s, n1 = re.subn(r"(APP_ID\s*=\s*)\d+", lambda m: m.group(1) + str(api_id), s, count=1)
    s, n2 = re.subn(r'(APP_HASH\s*=\s*)"[^"]*"', lambda m: m.group(1) + '"' + api_hash + '"', s, count=1)
    wr(files[0], s)
    log("KEYS: APP_ID %s, APP_HASH %s" % ("set" if n1 else "NOT FOUND", "set" if n2 else "NOT FOUND"))


def patch_gradle(root, package, abis):
    gradles = [
        p for p in walk(root)
        if p.endswith(".gradle") or p.endswith(".gradle.kts")
        or (p.endswith(".kt") and "/src/main/" not in p.replace("\\", "/") or
            p.endswith(".kt") and "build-logic" in p)
    ]
    n_pkg = n_suf = n_abi = 0
    for p in gradles:
        s = rd(p)
        o = s
        s, a = re.subn(r"(applicationId\s*=?\s*)[\"'][^\"']+[\"']", lambda m: m.group(1) + '"' + package + '"', s)
        s, b = re.subn(r"(applicationIdSuffix\s*=?\s*)[\"'][^\"']*[\"']", lambda m: m.group(1) + '""', s)
        abi_list = ", ".join('"%s"' % x for x in abis)
        s, c = re.subn(r"(abiFilters\s*=?\s*)(?:[\"'][^\"']*[\"']\s*,?\s*)+", lambda m: m.group(1) + abi_list, s)
        if s != o:
            wr(p, s)
        n_pkg += a
        n_suf += b
        n_abi += c
    log("GRADLE: applicationId x%d, suffix removed x%d, abiFilters -> %s x%d" % (n_pkg, n_suf, ",".join(abis), n_abi))


def patch_google_services(root, package):
    suffixes = ["", ".beta", ".debug", ".web", ".standalone"]
    # Our package first, plus the original Telegram ids as a safety net so the
    # Firebase check never blocks the build, wherever applicationId is set.
    bases = [package, "org.telegram.messenger"]
    clients = []
    i = 0
    for base in bases:
        for suf in suffixes:
            clients.append({
                "client_info": {
                    "mobilesdk_app_id": "1:123456789012:android:%016x" % (0xABCDEF0000 + i),
                    "android_client_info": {"package_name": base + suf},
                },
                "oauth_client": [],
                "api_key": [{"current_key": "AIzaSyDummyKeyForLocalBuildOnly0000000000"}],
                "services": {"appinvite_service": {"other_platform_oauth_client": []}},
            })
            i += 1
    data = {
        "project_info": {
            "project_number": "123456789012",
            "project_id": "ios-mod-dummy",
            "storage_bucket": "ios-mod-dummy.appspot.com",
        },
        "client": clients,
        "configuration_version": "1",
    }
    files = find(root, "google-services.json")
    if not files:
        d = os.path.join(root, "TMessagesProj_App")
        files = [os.path.join(d, "google-services.json")] if os.path.isdir(d) else []
    for p in files:
        wr(p, json.dumps(data, indent=2))
    log("FIREBASE: dummy google-services.json written to %d place(s) (push notifications will not work)" % len(files))


def patch_app_name(root, name):
    count = 0
    pat = re.compile(r'(<string\s+name="AppName"[^>]*>)[^<]*(</string>)')
    safe = escape(name).replace("'", "\\'")
    for p in walk(root):
        if p.endswith("strings.xml") and "/res/values" in p.replace("\\", "/"):
            s = rd(p)
            s2, n = pat.subn(lambda m: m.group(1) + safe + m.group(2), s)
            if n:
                wr(p, s2)
                count += n
    log("NAME: AppName replaced x%d -> %s" % (count, name))


def fix_missing_includes(root):
    """Remove single-line includeBuild(...) entries whose folder does not exist."""
    removed = []
    seen = 0
    pat = re.compile(r"^\s*includeBuild\s*\(?\s*[\"']([^\"']+)[\"']\s*\)?\s*;?\s*$")
    for p in walk(root):
        if os.path.basename(p) not in ("settings.gradle", "settings.gradle.kts"):
            continue
        base = os.path.dirname(p)
        lines = rd(p).split("\n")
        out = []
        changed = False
        for ln in lines:
            m = pat.match(ln)
            if m:
                seen += 1
                target = os.path.normpath(os.path.join(base, m.group(1)))
                if not os.path.isdir(target):
                    removed.append("%s -> %s" % (os.path.relpath(p, root), m.group(1)))
                    changed = True
                    continue
            out.append(ln)
        if changed:
            wr(p, "\n".join(out))
    log("INCLUDES: checked %d includeBuild lines, removed %d with missing folder" % (seen, len(removed)))
    for r in removed:
        log("INCLUDES: removed " + r)


def scan_app_id(root):
    """Diagnostics: where is applicationId defined?"""
    hits = []
    for p in walk(root):
        if not (p.endswith((".gradle", ".kts", ".properties")) or (p.endswith(".kt") and "build" in p.lower())):
            continue
        try:
            lines = rd(p).split("\n")
        except Exception:
            continue
        for n, ln in enumerate(lines, 1):
            if "applicationId" in ln or ('"org.telegram.messenger' in ln and "namespace" not in ln):
                hits.append("%s:%d: %s" % (os.path.relpath(p, root), n, ln.strip()[:110]))
    log("APPID: %d lines mention applicationId / org.telegram.messenger in build files" % len(hits))
    for h in hits[:25]:
        log("APPID:   " + h)


def write_sdk_needs(root, out):
    pkgs = []
    for p in walk(root):
        if os.path.basename(p) in ("build.gradle", "build.gradle.kts"):
            s = rd(p)
            m = re.search(r"ndkVersion\s*=?\s*[\"']([\d.]+)[\"']", s)
            if m:
                pkgs.append("ndk;" + m.group(1))
            m = re.search(r"cmake\s*\{[^}]*?version\s*=?\s*[\"']([\d.]+)[\"']", s, re.S)
            if m:
                v = m.group(1)
                pkgs.append({"3.10.2": "cmake;3.10.2.4988404"}.get(v, "cmake;" + v))
    pkgs = sorted(set(pkgs))
    wr(out, "\n".join(pkgs) + ("\n" if pkgs else ""))
    log("SDK: extra packages needed: " + (", ".join(pkgs) if pkgs else "none detected"))


def patch_ios_chat_list(root):
    base = os.path.join(root, "TMessagesProj", "src", "main")
    java = os.path.join(base, "java", "org", "telegram", "ui")
    changes = [["DialogsActivity.java","                actionBar.setTitle(ssb, statusDrawable);","                if (initialDialogsType == DIALOGS_TYPE_DEFAULT && !onlySelect && searchString == null) {\n                    actionBar.setCenterTitleAndGlass(true);\n                    actionBar.setTitle(getString(R.string.Chats), statusDrawable);\n                } else {\n                    actionBar.setTitle(ssb, statusDrawable);\n                }"],["DialogsActivity.java","int blurAlpha = isThemeLight ? 216 : ChatActivity.ACTION_BAR_BLUR_ALPHA;","int blurAlpha = isThemeLight ? 192 : ChatActivity.ACTION_BAR_BLUR_ALPHA;"],["DialogsActivity.java","searchItem = menu.addItem(0, R.drawable.outline_header_search).setIsSearchField(true, false);","searchItem = menu.addItem(0, initialDialogsType == DIALOGS_TYPE_DEFAULT && !onlySelect && folderId == 0 && communityId == 0\n            ? R.drawable.iosgram_search : R.drawable.outline_header_search).setIsSearchField(true, false);"],["DialogsActivity.java","floatingButton3.setImageResource(R.drawable.filled_fab_compose_32);","floatingButton3.setImageResource(R.drawable.iosgram_compose);"],["DialogsActivity.java","            searchAnimator.setDuration(show ? 200 : 180);\n            searchAnimator.setInterpolator(CubicBezierInterpolator.EASE_OUT);","            final boolean iosSearchMotion = initialDialogsType == DIALOGS_TYPE_DEFAULT && !onlySelect && folderId == 0 && communityId == 0 && !budget;\n            searchAnimator.setDuration(iosSearchMotion ? (show ? 500 : 400) : (show ? 200 : 180));\n            if (iosSearchMotion) {\n                // Critically damped and normalized: no overshoot on the shared alpha and scale animator.\n                final double end = 1.0 - 8.0 * Math.exp(-7.0);\n                searchAnimator.setInterpolator(t -> {\n                    final double x = 7.0 * t;\n                    return (float) ((1.0 - (1.0 + x) * Math.exp(-x)) / end);\n                });\n            } else {\n                searchAnimator.setInterpolator(CubicBezierInterpolator.EASE_OUT);\n            }"],["Components/ChatActivityEnterView.java","isInScheduleMode() ? R.drawable.input_schedule : R.drawable.send_plane_24, resourcesProvider, true","isInScheduleMode() ? R.drawable.input_schedule : R.drawable.iosgram_send, resourcesProvider, true"],["Components/ChatActivityEnterView.java","getResources().getDrawable(R.drawable.send_plane_24).mutate(); // [DICTATION]","getResources().getDrawable(R.drawable.iosgram_send).mutate(); // [DICTATION]"],["Components/ChatActivityEnterView.java","attachButton.setImageResource(R.drawable.msg_input_attach2);","attachButton.setImageResource(R.drawable.iosgram_attach);"],["ActionBar/ActionBarLayout.java","                        final boolean backAnimation = (newBackTransitions() ? x < dp(56) / 2 || velX < -1000 : x < containerView.getMeasuredWidth() / 3.0f) && (velX < 3500 || Math.abs(velX) < Math.abs(velY));","                        final boolean backAnimation;\n                        if (currentFragment instanceof ChatActivity && !newBackTransitions()) {\n                            final float progress = x / Math.max(1f, containerView.getMeasuredWidth());\n                            final boolean towardBack = velX >= dp(950) && velX > Math.abs(velY);\n                            final boolean reversing = velX <= -dp(450) && -velX > Math.abs(velY);\n                            backAnimation = ev.getActionMasked() == MotionEvent.ACTION_CANCEL || reversing\n                                    || (!towardBack && progress < 0.45f);\n                        } else {\n                            backAnimation = (newBackTransitions() ? x < dp(56) / 2 || velX < -1000 : x < containerView.getMeasuredWidth() / 3.0f) && (velX < 3500 || Math.abs(velX) < Math.abs(velY));\n                        }"],["ActionBar/ActionBarLayout.java","        boolean overrideTransition = currentFragment.shouldOverrideSlideTransition(false, backAnimation);","        boolean overrideTransition = currentFragment.shouldOverrideSlideTransition(false, backAnimation);\n        final boolean iosChatSettle = currentFragment instanceof ChatActivity && !predictiveBackInProgress;"],["ActionBar/ActionBarLayout.java","            int duration = Math.max((int) (200.0f / containerView.getMeasuredWidth() * distToMove), newBackTransitions() ? 380 : 50);","            int duration = iosChatSettle ? 270 : Math.max((int) (200.0f / containerView.getMeasuredWidth() * distToMove), newBackTransitions() ? 380 : 50);"],["ActionBar/ActionBarLayout.java","            int duration = Math.max((int) (320.0f / containerView.getMeasuredWidth() * distToMove), newBackTransitions() ? 320 : 120);","            int duration = iosChatSettle ? 330 : Math.max((int) (320.0f / containerView.getMeasuredWidth() * distToMove), newBackTransitions() ? 320 : 120);"],["MainTabsActivity.java","    /**\n     * The first two pages follow the news_feed app config: News, Chats when it lets this user have News; Chats, Contacts\n     * when it doesn't. The app starts at Chats either way ({@link #getStartPosition}).\n     */\n    private int positionChats() {\n        return newsTabShown ? 1 : 0;\n    }\n    private int positionNewsOrContacts() {\n        return newsTabShown ? 0 : 1;\n    }\n    /** Settings, or Calls when the user asked for that tab; with News there is no Calls tab. */\n    private static final int POSITION_CALLS_OR_SETTINGS = 2;\n    private static final int POSITION_PROFILE = 3;\n\n    private static final int INDEX_CHATS = 0;\n    private static final int INDEX_NEWS = 1;\n    private static final int INDEX_CONTACTS = 2;\n    private static final int INDEX_SETTINGS = 3;\n    private static final int INDEX_CALLS = 4;\n    private static final int INDEX_PROFILE = 5;\n\n    /** The tabs left to right: News before Chats, Contacts after it (only one of the two is shown). */\n    private static final int[] TABS_ORDER = {INDEX_NEWS, INDEX_CHATS, INDEX_CONTACTS, INDEX_SETTINGS, INDEX_CALLS, INDEX_PROFILE};\n\n    private int indexToPosition(int index) {\n        switch (index) {\n            case INDEX_CHATS: return positionChats();\n            case INDEX_NEWS:\n            case INDEX_CONTACTS: return positionNewsOrContacts();\n            case INDEX_SETTINGS:\n            case INDEX_CALLS: return POSITION_CALLS_OR_SETTINGS;\n            default: return POSITION_PROFILE;\n        }\n    }\n\n","    private static final int POSITION_CONTACTS = 0;\n    private static final int POSITION_CALLS = 1;\n    private static final int POSITION_CHATS = 2;\n    private static final int POSITION_SETTINGS = 3;\n    private static final int INDEX_CHATS = 0;\n    private static final int INDEX_NEWS = 1;\n    private static final int INDEX_CONTACTS = 2;\n    private static final int INDEX_SETTINGS = 3;\n    private static final int INDEX_CALLS = 4;\n    private static final int INDEX_PROFILE = 5;\n    private static final int[] TABS_ORDER = {INDEX_CONTACTS, INDEX_CALLS, INDEX_CHATS, INDEX_SETTINGS};\n\n    private int positionChats() {\n        return POSITION_CHATS;\n    }\n\n    private int indexToPosition(int index) {\n        switch (index) {\n            case INDEX_CONTACTS: return POSITION_CONTACTS;\n            case INDEX_CALLS: return POSITION_CALLS;\n            case INDEX_CHATS: return POSITION_CHATS;\n            case INDEX_SETTINGS: return POSITION_SETTINGS;\n            default: return -2;\n        }\n    }\n\n"],["MainTabsActivity.java","        // the pages are made by these two, and checkOptionalTabs() keeps them, the tabs and the pages together\n        newsTabShown = getMessagesController().newsFeedAllowed();\n        callsTabShown = getMessagesController().callsTabShown();\n",""],["MainTabsActivity.java","    private boolean newsTabShown, callsTabShown;","    // News remains outside the four-tab iOS-style pager.\n    private static final boolean newsTabShown = false;"],["MainTabsActivity.java","        tabs[INDEX_PROFILE].setOnLongClickListener(this::openAccountSelector);","        tabs[INDEX_SETTINGS].setOnLongClickListener(this::openAccountSelector);"],["MainTabsActivity.java","        tabsView.addTabToIgnoreClick(tabs[INDEX_PROFILE]);","        tabsView.addTabToIgnoreClick(tabs[INDEX_SETTINGS]);"],["MainTabsActivity.java","        o.add(R.drawable.msg_archive_hide, getString(R.string.HideCallTab), () -> {\n            getUserConfig().setShowCallsTab(false);\n            NotificationCenter.getInstance(currentAccount).postNotificationName(NotificationCenter.callTabsVisibleToggled);\n        });\n",""],["MainTabsActivity.java","            if (currentPosition != POSITION_PROFILE) {\n                dropFragmentAtPosition(POSITION_PROFILE);\n            }\n",""],["MainTabsActivity.java","    @Override\n    protected BaseFragment createBaseFragmentAt(int position) {\n        if (position == positionNewsOrContacts()) {\n            if (newsTabShown) {\n                return new NewsActivity();\n            }\n            Bundle args = new Bundle();\n            args.putBoolean(\"needPhonebook\", true);\n            args.putBoolean(\"needFinishFragment\", false);\n            args.putBoolean(\"hasMainTabs\", true);\n            return new ContactsActivity(args);\n        } else if (position == POSITION_CALLS_OR_SETTINGS) {\n            if (callsTabShown) {\n                Bundle args = new Bundle();\n                args.putBoolean(\"needFinishFragment\", false);\n                args.putBoolean(\"hasMainTabs\", true);\n                return new CallLogActivity(args);\n            }\n            Bundle args = new Bundle();\n            args.putBoolean(\"hasMainTabs\", true);\n            return new SettingsActivity(args);\n        } else if (position == positionChats()) {\n            Bundle args = new Bundle();\n            args.putBoolean(\"hasMainTabs\", true);\n            dialogsActivity = new DialogsActivity(args);\n            dialogsActivity.setMainTabsActivityController(new MainTabsActivityControllerImpl());\n            return dialogsActivity;\n        } else if (position == POSITION_PROFILE) {\n            Bundle args = new Bundle();\n            args.putLong(\"user_id\", UserConfig.getInstance(currentAccount).getClientUserId());\n            args.putBoolean(\"my_profile\", true);\n            // args.putBoolean(\"expandPhoto\", true);\n            args.putBoolean(\"hasMainTabs\", true);\n            return new ProfileActivity(args);\n        }\n        return null;\n    }\n\n","    @Override\n    protected BaseFragment createBaseFragmentAt(int position) {\n        Bundle args = new Bundle();\n        args.putBoolean(\"hasMainTabs\", true);\n        switch (position) {\n            case POSITION_CONTACTS:\n                args.putBoolean(\"needPhonebook\", true);\n                args.putBoolean(\"needFinishFragment\", false);\n                return new ContactsActivity(args);\n            case POSITION_CALLS:\n                args.putBoolean(\"needFinishFragment\", false);\n                return new CallLogActivity(args);\n            case POSITION_CHATS:\n                dialogsActivity = new DialogsActivity(args);\n                dialogsActivity.setMainTabsActivityController(new MainTabsActivityControllerImpl());\n                return dialogsActivity;\n            case POSITION_SETTINGS:\n                return new SettingsActivity(args);\n            default:\n                return null;\n        }\n    }\n\n"],["MainTabsActivity.java","    /** News or Contacts, Calls or Settings: the tabs and their pages follow the news_feed app config and the user's Calls tab setting. */\n    private void checkOptionalTabs() {\n        final boolean news = getMessagesController().newsFeedAllowed();\n        final boolean calls = getMessagesController().callsTabShown();\n        final boolean newsChanged = news != newsTabShown, callsChanged = calls != callsTabShown;\n        if (!newsChanged && !callsChanged) {\n            return;\n        }\n        if (destroyed) {\n            return; // a deferred check after the tabs were closed\n        }\n        if (newsChanged && fragmentView != null && viewPager != null && (viewPager.isTouch() || viewPager.isManualScrolling())) {\n            // News moves Chats between the first and the second page: the pages swap only while the pager rests. A second\n            // page left from a drag the pager refused doesn't hold it up: setPosition() removes it.\n            optionalTabsPending = true;\n            return;\n        }\n        newsTabShown = news;\n        callsTabShown = calls;\n        if (newsChanged) {\n            // Chats and the page that was News or Contacts change places, each with its fragment (Chats keeps its state\n            // and stays on screen if it was); then that page, of the wrong kind now, is replaced as Calls or Settings is.\n            swapFragmentPositions(0, 1);\n            final boolean replaceFirst = replaceFragmentAtPosition[0];\n            replaceFragmentAtPosition[0] = replaceFragmentAtPosition[1];\n            replaceFragmentAtPosition[1] = replaceFirst;\n            replaceFragmentAtPosition[positionNewsOrContacts()] = true;\n        }\n        if (callsChanged) replaceFragmentAtPosition[POSITION_CALLS_OR_SETTINGS] = true;\n        if (fragmentView != null && tabsView != null) {\n            checkUi_optionalTabsVisible(fragmentView.isAttachedToWindow());\n            checkContactsTabBadge();\n            if (newsChanged) selectTab(viewPager.getCurrentPosition(), false);\n        }\n        checkReplacedFragments(false);\n    }\n\n    /**\n     * Drops the pages marked in {@link #replaceFragmentAtPosition}: each is made anew, of its new kind, when it is next opened.\n     * A page is never dropped while the pager shows it: the one the pager rests on first gives way to Chats, and while the pager\n     * moves (a swipe, or a scroll to a tab, may hold the page as one of its two) the scroll's end comes back here.\n     */\n    private void checkReplacedFragments(boolean fromScrollEnd) {\n        if (fragmentView == null || viewPager == null) {\n            // no views: the pager made with them binds the new page\n            for (int position = 0; position < replaceFragmentAtPosition.length; position++) {\n                if (replaceFragmentAtPosition[position]) {\n                    dropFragmentAtPosition(position);\n                    replaceFragmentAtPosition[position] = false;\n                }\n            }\n            return;\n        }\n        if (viewPager.isTouch() || viewPager.isManualScrolling() || viewPager.getViewPages()[1] != null) {\n            return;\n        }\n        final int currentPosition = viewPager.getCurrentPosition();\n        for (int position = 0; position < replaceFragmentAtPosition.length; position++) {\n            if (!replaceFragmentAtPosition[position]) {\n                continue;\n            }\n            if (currentPosition != position) {\n                dropFragmentAtPosition(position);\n                replaceFragmentAtPosition[position] = false;\n            } else if (fromScrollEnd) {\n                // the pager is still ending its scroll: it starts the next one after that\n                AndroidUtilities.runOnUIThread(() -> checkReplacedFragments(false));\n            } else {\n                viewPager.scrollToPosition(positionChats());\n                selectTab(positionChats(), true);\n            }\n        }\n    }\n\n    private void checkUi_optionalTabsVisible(boolean animated) {\n        if (tabsView != null) {\n            tabsView.setViewVisible(tabs[INDEX_NEWS], newsTabShown, animated);\n            tabsView.setViewVisible(tabs[INDEX_CONTACTS], !newsTabShown, animated);\n            tabsView.setViewVisible(tabs[INDEX_SETTINGS], !callsTabShown, animated);\n            tabsView.setViewVisible(tabs[INDEX_CALLS], callsTabShown, animated);\n        }\n    }\n\n","    private void checkOptionalTabs() {\n        // The iOS-style pager uses a fixed page mapping, not the remote News/Calls layout.\n    }\n\n    private void checkReplacedFragments(boolean fromScrollEnd) {\n        // A fixed page mapping never needs deferred page replacement.\n    }\n\n    private void checkUi_optionalTabsVisible(boolean animated) {\n        // Only the four tabs in TABS_ORDER are attached to the layout.\n    }\n\n"],["MainTabsActivity.java","                final View v = tabs[INDEX_PROFILE];","                final View v = tabs[INDEX_SETTINGS];"],["MainTabsActivity.java","        final float animatedPosition = viewPager.getPositionAnimated();\n        final float isProfile = 1f - MathUtils.clamp(Math.abs(POSITION_PROFILE - animatedPosition), 0, 1);\n        final float hide = 1f - AndroidUtilities.getNavigationBarThirdButtonsFactor(0, 1f, navigationBarHeight);\n        float alpha = (1f - isProfile * hide) * animatorTabsVisible.getFloatValue();\n        if (tabletLayout) {","        float alpha = animatorTabsVisible.getFloatValue();\n        if (tabletLayout) {"],["MainTabsActivity.java","        fadeView.setTranslationY(isProfile * dp(48));\n",""],["MainTabsActivity.java","What the first two pages and the page at {@link #POSITION_CALLS_OR_SETTINGS} are now. Known from the constructor on:","The contact tab stays available in the fixed four-tab pager."],["MainTabsActivity.java","        // newsTabShown and callsTabShown are set in the constructor (Chats may already be placed); a change since then\n        // goes through checkOptionalTabs(), which moves the pages with them\n",""],["Components/ProfileActionsView.java","        xpadding = dpf2(14);\n        ypadding = dpf2(12);","        xpadding = dpf2(16);\n        ypadding = dpf2(8);"],["Components/AudioPlayerAlert.java","                final int padding = (b != null && imageReceiver.hasImageLoaded() || imageReceiver.hasBitmapImage()) ? AndroidUtilities.dp(64) : 0;\n                setCustomPaddingRight(padding, true);","                // Artwork has its own leading column; no trailing inset is needed."],["Components/AudioPlayerAlert.java","playerLayout.addView(coverContainer, LayoutHelper.createFrame(44, 44, Gravity.TOP | Gravity.RIGHT, 0, 20, 20, 0));","playerLayout.addView(coverContainer, LayoutHelper.createFrame(46, 46, Gravity.TOP | Gravity.LEFT, 20, 17, 0, 0));"],["Components/AudioPlayerAlert.java","playerLayout.addView(titleTextView, LayoutHelper.createFrame(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT, Gravity.TOP | Gravity.LEFT, 20, 20, 20, 0));","playerLayout.addView(titleTextView, LayoutHelper.createFrame(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT, Gravity.TOP | Gravity.LEFT, 78, 20, 20, 0));"],["Components/AudioPlayerAlert.java","playerLayout.addView(authorTextView, LayoutHelper.createFrame(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT, Gravity.TOP | Gravity.LEFT, 14, 47, 20, 0));","playerLayout.addView(authorTextView, LayoutHelper.createFrame(LayoutHelper.MATCH_PARENT, LayoutHelper.WRAP_CONTENT, Gravity.TOP | Gravity.LEFT, 72, 42, 20, 0));"],["Components/AudioPlayerAlert.java","seekBarView.setLineWidth(4);","seekBarView.setLineWidth(7);"],["Components/AudioPlayerAlert.java","imageViews[i].setRoundRadius(dp(4));","imageViews[i].setRoundRadius(dp(10));"],["Components/AudioPlayerAlert.java","bigAlbumConver.setRoundRadius(dp(8));","bigAlbumConver.setRoundRadius(dp(10));"],["Components/AudioPlayerAlert.java","playButton.setImageDrawable(playPauseDrawable = new PlayPauseDrawable(28));","playButton.setImageDrawable(playPauseDrawable = new PlayPauseDrawable(34));"],["Components/blur3/drawable/color/impl/BlurredBackgroundProviderImpl.java","    public static BlurredBackgroundProvider mainTabs(Theme.ResourcesProvider resourcesProvider) {\n        return new BlurredBackgroundProviderBuilder(resourcesProvider)\n            .setBackgroundColor((r, isDark) -> {\n                final float alpha = LiteMode.isEnabled(LiteMode.FLAG_LIQUID_GLASS) ? 0.85f : 0.76f;\n                final int colorBg = Theme.getColor(Theme.key_windowBackgroundWhite, r);\n                final int colorTarget = Theme.getColor(Theme.key_glass_targetMainTabs, r);\n                return solveSrcColor(colorBg, colorTarget, alpha);\n            })\n            .setStrokeColorTop(0x11000000, 0x06FFFFFF)\n            .setStrokeColorBottom(0x20000000, 0x11FFFFFF)\n            .setShadowColor(0x20000000, 0x04FFFFFF)\n            .setShadowLayer(dpf2(2.667f), 0, dpf2(0.85f))\n            .setStrokeWidth(dpf2(0.4f), dpf2(0.4f))\n            .build();\n    }\n\n","    public static BlurredBackgroundProvider mainTabs(Theme.ResourcesProvider resourcesProvider) {\n        return new BlurredBackgroundProviderBuilder(resourcesProvider)\n            .setBackgroundColor((r, isDark) -> {\n                final float alpha = LiteMode.isEnabled(LiteMode.FLAG_LIQUID_GLASS) ? 0.80f : 0.76f;\n                final int colorBg = Theme.getColor(Theme.key_windowBackgroundWhite, r);\n                final int colorTarget = Theme.getColor(Theme.key_glass_targetMainTabs, r);\n                return solveSrcColor(colorBg, colorTarget, alpha);\n            })\n            .setStrokeColorTop(0x38FFFFFF, 0x22FFFFFF)\n            .setStrokeColorBottom(0x18000000, 0x12FFFFFF)\n            .setShadowColor(0x20000000, 0x04FFFFFF)\n            .setShadowLayer(dpf2(2.667f), 0, dpf2(0.85f))\n            .setStrokeWidth(dpf2(0.4f), dpf2(0.4f))\n            .build();\n    }\n\n"],["Components/ProfileActionsView.java","            this.text = new Text(cs, 11, AndroidUtilities.bold())","            this.text = new Text(cs, 11, android.graphics.Typeface.DEFAULT)"],["Components/AudioPlayerAlert.java","            ScrimOptions.makeGlobalBlurBitmaps((bitmapBg, bitmapOptions) ->\n                blurredView.setBackground(new BitmapDrawable(bitmapBg)));","            ScrimOptions.makeGlobalBlurBitmaps((bitmapBg, bitmapOptions) -> {\n                if (blurredView.getTag() != null && bitmapBg != null) {\n                    blurredView.setBackground(new BitmapDrawable(getContext().getResources(), bitmapBg));\n                }\n            });"],["Components/AudioPlayerAlert.java","            blurredView.animate().alpha(1.0f).setDuration(180).setListener","            blurredView.animate().alpha(1.0f).setDuration(240)\n                .setInterpolator(new android.view.animation.PathInterpolator(0.18f, 0.72f, 0.22f, 1f)).setListener"],["Components/AudioPlayerAlert.java","            bigAlbumConver.animate().scaleX(1f).scaleY(1f).setDuration(180).start();","            bigAlbumConver.animate().scaleX(1f).scaleY(1f).setDuration(240)\n                .setInterpolator(new android.view.animation.PathInterpolator(0.18f, 0.72f, 0.22f, 1f)).start();"],["Components/AudioPlayerAlert.java","                        bigAlbumConver.setImageBitmap(null);\n                        blurredAnimationInProgress = false;","                        bigAlbumConver.setImageBitmap(null);\n                        blurredView.setBackground(null);\n                        blurredAnimationInProgress = false;"],["Components/AudioPlayerAlert.java","                bigAlbumConver.setImageBitmap(null);\n                bigAlbumConver.setScaleX(0.9f);","                bigAlbumConver.setImageBitmap(null);\n                blurredView.setBackground(null);\n                bigAlbumConver.setScaleX(0.9f);"],["SettingsActivity.java","        private final TextView valueView;\n        private final boolean mini;","        private final TextView valueView;\n        private final ImageView iosDisclosure;\n        private final boolean mini;"],["SettingsActivity.java","            valueView = new TextView(context);\n            valueView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 16);\n            if (LocaleController.isRTL) {","            valueView = new TextView(context);\n            valueView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 15);\n            iosDisclosure = new ImageView(context);\n            iosDisclosure.setImageResource(R.drawable.iosgram_disclosure);\n            iosDisclosure.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);\n            iosDisclosure.setScaleX(LocaleController.isRTL ? -1f : 1f);\n            if (!mini && LocaleController.isRTL) {\n                addView(iosDisclosure, LayoutHelper.createLinear(12, 16, Gravity.CENTER_VERTICAL, 14, 0, 0, 0));\n            }\n            if (LocaleController.isRTL) {"],["SettingsActivity.java","                addView(valueView, LayoutHelper.createLinear(LayoutHelper.WRAP_CONTENT, LayoutHelper.WRAP_CONTENT, Gravity.CENTER_VERTICAL, 0, 0, 20, 0));\n            }\n            updateColors();","                addView(valueView, LayoutHelper.createLinear(LayoutHelper.WRAP_CONTENT, LayoutHelper.WRAP_CONTENT, Gravity.CENTER_VERTICAL, 0, 0, mini ? 20 : 8, 0));\n            }\n            if (!mini && !LocaleController.isRTL) {\n                addView(iosDisclosure, LayoutHelper.createLinear(12, 16, Gravity.CENTER_VERTICAL, 0, 0, 14, 0));\n            }\n            updateColors();"],["SettingsActivity.java","            valueView.setTextColor(Theme.getColor(Theme.key_windowBackgroundWhiteBlueText, resourcesProvider));\n            iconBackground.setDrawBorder","            valueView.setTextColor(Theme.getColor(Theme.key_windowBackgroundWhiteGrayText, resourcesProvider));\n            iosDisclosure.setColorFilter(Theme.getColor(Theme.key_windowBackgroundWhiteGrayText, resourcesProvider));\n            iconBackground.setDrawBorder"],["SettingsActivity.java","                    item.text,\n                    item.subtext,\n                    item.textValue\n                );","                    item.text,\n                    item.id >= 1 && item.id <= 10 ? null : item.subtext,\n                    item.textValue\n                );"],["SettingsActivity.java","MeasureSpec.makeMeasureSpec(dp(mini ? 44 : twoLines ? 60 : 50), MeasureSpec.EXACTLY)","MeasureSpec.makeMeasureSpec(dp(mini ? 44 : twoLines ? 60 : 46), MeasureSpec.EXACTLY)"]]
    pending = {}
    for file, before, after in changes:
        path = os.path.join(java, file)
        source = pending[path] if path in pending else rd(path)
        if source.count(before) != 1:
            raise SystemExit("iOS chat-list patch no longer matches pinned Telegram: " + file)
        pending[path] = source.replace(before, after, 1)
    path = os.path.join(java, "ActionBar", "ActionBarLayout.java")
    before = "                if (newBackTransitions()) {\n                    animatorSet.setInterpolator(CubicBezierInterpolator.EASE_OUT_QUINT);\n                }"
    after = "                if (iosChatSettle) {\n                    animatorSet.setInterpolator(t -> {\n                        final double xSpring = 7.0 * t;\n                        return (float) ((1.0 - (1.0 + xSpring) * Math.exp(-xSpring)) / (1.0 - 8.0 * Math.exp(-7.0)));\n                    });\n                } else if (newBackTransitions()) {\n                    animatorSet.setInterpolator(CubicBezierInterpolator.EASE_OUT_QUINT);\n                }"
    if pending[path].count(before) != 2:
        raise SystemExit("iOS swipe spring patch no longer matches pinned Telegram")
    pending[path] = pending[path].replace(before, after)
    for path, source in pending.items():
        wr(path, source)
    for name, xml in [["iosgram_search.xml","<vector xmlns:android=\"http://schemas.android.com/apk/res/android\" android:width=\"24dp\" android:height=\"24dp\" android:viewportWidth=\"24\" android:viewportHeight=\"24\">\n    <path android:fillColor=\"#00000000\" android:strokeColor=\"#FFFFFFFF\" android:strokeWidth=\"1.8\" android:strokeLineCap=\"round\" android:strokeLineJoin=\"round\" android:pathData=\"M10.5,4.5 A6,6 0,1 0,10.5 16.5 A6,6 0,1 0,10.5 4.5 M15,15 L20,20\" />\n</vector>\n"],["iosgram_compose.xml","<vector xmlns:android=\"http://schemas.android.com/apk/res/android\" android:width=\"32dp\" android:height=\"32dp\" android:viewportWidth=\"24\" android:viewportHeight=\"24\">\n    <path android:fillColor=\"#00000000\" android:strokeColor=\"#FFFFFFFF\" android:strokeWidth=\"1.8\" android:strokeLineCap=\"round\" android:strokeLineJoin=\"round\" android:pathData=\"M13,5 H6 Q4,5 4,7 V18 Q4,20 6,20 H17 Q19,20 19,18 V12 M10,14 L10.7,10.7 L18,3.4 Q19,2.4 20,3.4 L20.6,4 Q21.6,5 20.6,6 L13.3,13.3 Z\" />\n</vector>\n"],["iosgram_send.xml","<vector xmlns:android=\"http://schemas.android.com/apk/res/android\" android:width=\"24dp\" android:height=\"24dp\" android:viewportWidth=\"24\" android:viewportHeight=\"24\">\n    <path android:fillColor=\"#00000000\" android:strokeColor=\"#FFFFFFFF\" android:strokeWidth=\"2\" android:strokeLineCap=\"round\" android:strokeLineJoin=\"round\" android:pathData=\"M12,19 V5 M6.4,10.6 L12,5 L17.6,10.6\" />\n</vector>\n"],["iosgram_attach.xml","<vector xmlns:android=\"http://schemas.android.com/apk/res/android\" android:width=\"24dp\" android:height=\"24dp\" android:viewportWidth=\"24\" android:viewportHeight=\"24\">\n    <path android:fillColor=\"#00000000\" android:strokeColor=\"#FFFFFFFF\" android:strokeWidth=\"2\" android:strokeLineCap=\"round\" android:strokeLineJoin=\"round\" android:pathData=\"M8.3,13.7 L14.5,7.5 Q16,6 17.5,7.5 Q19,9 17.5,10.5 L9.2,18.8 Q6.8,21.2 4.6,19 Q2.4,16.8 4.8,14.4 L13.2,6 Q16.3,2.9 19.4,6 Q22.5,9.1 19.4,12.2 L11.4,20.2\" />\n</vector>\n"],["iosgram_disclosure.xml","<vector xmlns:android=\"http://schemas.android.com/apk/res/android\" android:width=\"12dp\" android:height=\"16dp\" android:viewportWidth=\"12\" android:viewportHeight=\"16\"><path android:fillColor=\"#00000000\" android:strokeColor=\"#FFFFFFFF\" android:strokeWidth=\"1.6\" android:strokeLineCap=\"round\" android:strokeLineJoin=\"round\" android:pathData=\"M4,3 L8.5,8 L4,13\" /></vector>\n"]]:
        wr(os.path.join(base, "res", "drawable", name), xml)
    install_ios_tab_animations(base)
    log("IOS UI: Chats header and backdrop, search and chat swipe settling, composer icons, four iOS-order glass tabs, profile action spacing, player layout and artwork motion, glass rim tuning, compact settings rows and RTL disclosure arrows")


def install_ios_tab_animations(base):
    """Use Telegram-iOS's published Lottie resources with Android's existing tab view."""
    import hashlib
    import json
    from urllib.request import urlopen
    from urllib.error import URLError
    from pathlib import Path
    import time

    revision = "4334a025cfdfcbf10ed5d98d5f07914797e7c19f"
    base_url = f"https://raw.githubusercontent.com/TelegramMessenger/Telegram-iOS/{revision}/submodules/TelegramUI/Resources/Animations/"
    expected = {
        "Calls": ("ec61e534629296b0a919c92f9cfd6f4a8f79ac35252da2edd58de743e04faf99", 42),
        "Chats": ("680c0d7b2ff08f05c57e0282eaeb4796acce6223f6f153abd7b8091399bbe3dd", 37),
        "Contacts": ("5def98f48197bf77c69f0097d1b1151b4a672614c778dcf461c94bd1672e350c", 35),
        "Settings": ("e7ed43127527806465f212e2d4a812f2f7e15a59558f883ff7ed4a19bef3b7b9", 44),
    }
    resources = Path(base) / "res" / "raw"
    validated = []
    for name, (digest, frames) in expected.items():
        target = resources / f"tab_{name.lower()}.json"
        if not target.is_file():
            raise SystemExit("Android tab resource not found: " + target.name)
        for attempt in range(3):
            try:
                with urlopen(base_url + f"Tab{name}.json", timeout=20) as response:
                    content = response.read(100_001)
                break
            except (URLError, TimeoutError):
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
        if len(content) > 100_000 or hashlib.sha256(content).hexdigest() != digest:
            raise SystemExit("iOS tab animation digest mismatch: " + name)
        animation = json.loads(content)
        if (animation.get("w"), animation.get("h"), animation.get("fr"), animation.get("ip"), animation.get("op")) != (512, 512, 60, 0, frames) or not animation.get("layers"):
            raise SystemExit("Unexpected iOS tab animation metadata: " + name)
        validated.append((target, content, frames))
    for target, content, frames in validated:
        target.write_bytes(content)
        log(f"IOS TAB: {target.name}, {frames} frames at 60 fps, verified upstream digest")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--api-id", required=True)
    ap.add_argument("--api-hash", required=True)
    ap.add_argument("--name", default="iOS Gram")
    ap.add_argument("--package", default="org.iosgram.app")
    ap.add_argument("--abis", default="arm64-v8a")
    ap.add_argument("--report", default="patch-report.txt")
    ap.add_argument("--sdk-out", default="sdk-packages.txt")
    a = ap.parse_args()

    if not os.path.isdir(a.src):
        print("source folder not found:", a.src)
        sys.exit(1)
    if not re.fullmatch(r"\d+", a.api_id) or not re.fullmatch(r"[0-9a-fA-F]{32}", a.api_hash):
        print("api_id / api_hash look wrong")
        sys.exit(1)

    patch_buildvars(a.src, a.api_id, a.api_hash)
    patch_gradle(a.src, a.package, a.abis.split(","))
    patch_google_services(a.src, a.package)
    patch_app_name(a.src, a.name)
    patch_colors(a.src)
    patch_ios_chat_list(a.src)
    fix_missing_includes(a.src)
    scan_app_id(a.src)
    write_sdk_needs(a.src, a.sdk_out)
    wr(a.report, "\n".join(REPORT) + "\n")


if __name__ == "__main__":
    main()
