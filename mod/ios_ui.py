"""Native Telegram Android UI changes. Run on a fresh checkout via patch.py."""
from hashlib import sha256
from pathlib import Path
import json
import re
import time
from urllib.request import urlopen
from urllib.error import URLError

# TelegramMessenger/Telegram-iOS, submodules/TelegramUI/Resources/Animations.
# Pin both the source revision and each resource. Never execute remote code.
REV = "4334a025cfdfcbf10ed5d98d5f07914797e7c19f"
ICONS = {
    "Calls": "ec61e534629296b0a919c92f9cfd6f4a8f79ac35252da2edd58de743e04faf99",
    "Chats": "680c0d7b2ff08f05c57e0282eaeb4796acce6223f6f153abd7b8091399bbe3dd",
    "Contacts": "5def98f48197bf77c69f0097d1b1151b4a672614c778dcf461c94bd1672e350c",
    "Settings": "e7ed43127527806465f212e2d4a812f2f7e15a59558f883ff7ed4a19bef3b7b9",
}


INPUT = {
    "ios_attach": ("IconAttachment.imageset/ModernConversationAttach", "51a27756da33aaed09a5955026b4cc4af4647d975d453ebcba8385890a152725"),
    "ios_mic": ("IconMicrophone.imageset/ModernConversationMicButton", "1dfb9333df04c8070225a12d0b1e4b769ed0f00da74ad733050875f7c6123f8c"),
    "ios_video": ("IconVideo.imageset/RecordVideoIcon", "f493e336a477b4c7c4a35f219645e939ced0a18c2c7bd09ba8dcba022ac37f3b"),
}


# Resource names in the Android client, then upstream iOS Lottie names and digests.
MOTION = {
    "chats_archive": ("anim_archive", "0abb0fa7a008348155871c27caa7f5fe575d7bed4cb8d4b1c1800340dc6b15e8"),
    "chats_unarchive": ("anim_unarchive", "af2d895b0a3969b55b587209434eda1c273e09d7f346b9167992cb3a1dcf1ed0"),
    "ios_mic_to_video": ("anim_micToVideo", "814ad6ac087f7e40eb083759436805fad9a1f01b378e01ecaffaf9f0efd7fce8"),
    "ios_video_to_mic": ("anim_videoToMic", "58301ee95b5fe09985b7d11ad71d699e8718d47daf87836584d5296015052e42"),
    "keyboard_to_smile": ("input_anim_keyToSmile", "41a629871ba074a4462e01807868a407d3ddc4ba99a10c15d646487ce244725f"),
    "keyboard_to_sticker": ("input_anim_keyToSticker", "e4fbea8a1292f5e510f7d2b4e24bbe5132935b225c2301bd33bb5cd647500bdd"),
    "msg_emoji_activities": ("emojicat_activity", "6d96c601ed2057d9d78b8c38f0b0e253c13ebfed2dfb93d11dda6289666bf87f"),
    "msg_emoji_cat": ("emojicat_animals", "8496a04cfc8669cbe75910ce6148c56cfb8f431e56e2c5cfd0c3762dd018021d"),
    "msg_emoji_flags": ("emojicat_flags", "d37e15e836cf09a5a9d2ad7c8f6013955b26780f1efb582ca282d7d4f18e3bba"),
    "msg_emoji_food": ("emojicat_food", "d34acf5196f56c4ad182ba725cedaca3271ca6f98ad4033b27e343ebfa0dc325"),
    "msg_emoji_objects": ("emojicat_objects", "7182e679dd7e8424cc5bb642420d75e2f2d918d86ad467511df598d30ff628ca"),
    "msg_emoji_other": ("emojicat_symbols", "bf991eea834481d2e7bba2b6e29206dbc6fc5965a6faa3d5f458e969920a300b"),
    "msg_emoji_smiles": ("emojicat_smiles", "2bcdeab4a890538a7ea168dd3cdf2d91ffca5ecec27e7fafa8e3c45a77ec1a6b"),
    "msg_emoji_travel": ("emojicat_places", "fbc2e8d5b079ddf5798e42b6826e04b2bae016edb6fd56a0d7f71ac26a5a8be8"),
    "profile_leave": ("anim_profileleave", "ac38f1d1e562a5211dcf8c0162fd09877e4a9c07e8914c9455781a7463f42cc9"),
    "profile_muting": ("anim_profilemute", "c15e2fea5ca56b6a359d7aec7538d880630795d980c1778883981f17c2d9755a"),
    "profile_unmuting": ("anim_profileunmute", "e5988038c14dea4e67fa7a5b7a0236dd28099e73e564fba0eb4feaca01ac2dfe"),
    "profile_voicechat": ("anim_profilevc", "bcc353228e90cf588c2f2ef8f6693973b70ec569dad9abdd898837d0ce6d306a"),
    "smile_to_keyboard": ("input_anim_smileToKey", "0c4f8e49a99e339821d8569ee85d41d08a9399b3d6f818451250d2932f61d4b5"),
    "smile_to_sticker": ("input_anim_smileToSticker", "01b9a8def783012767e35a117f5d1a36e178f077fbbefe83a2ad4f5c34cca150"),
    "sticker_to_keyboard": ("input_anim_stickerToKey", "e1eb66fd2904cf1b9c3d7871938e3a9de731d2655f69bdb4a85e4639d6ffbbcd"),
    "sticker_to_smile": ("input_anim_stickerToSmile", "8e594a19c0ab6191b3f9dddd4ace59f052f39b1d90406beffbf77622cb37d11d"),
    "swipe_delete": ("anim_delete", "64158b35934cfedf33a6416da3c7a1bf2880a263c4a90dd416051d8741d22a8b"),
    "swipe_mute": ("anim_mute", "5049048f13dd01d9ae10d0de827d52677074baf2ded5ffeeb8c303b88c2ee6b1"),
    "swipe_pin": ("anim_pin", "40602cd3ab22369aaaac06a0cf8f9c00d01aa5a4a82c3c782379cdfcd0da1d76"),
    "swipe_read": ("anim_read", "bb06b6482e23c3a41f88cea30a240eca12c4d76f6eadfe5c27bb9fec50be7429"),
    "swipe_unmute": ("anim_unmute", "7a712cc96e6fa66decc411475516f2189fec568f61868a02182685d6c88daea0"),
    "swipe_unpin": ("anim_unpin", "f89e339bbb87ea1070b2bb6da673ead94423f4c5375786de3bf38f45a2eed4b5"),
    "swipe_unread": ("anim_unread", "caf129482a906a0253e32c4e984359d09488c7d47b2fa1e282a9fb84bbc9f881"),
}


def icon(name):
    url = f"https://raw.githubusercontent.com/TelegramMessenger/Telegram-iOS/{REV}/submodules/TelegramUI/"
    if name in MOTION:
        source, digest = MOTION[name]
        url += f"Resources/Animations/{source}.json"
    elif name in INPUT:
        path, digest = INPUT[name]
        url += f"Images.xcassets/Chat/Input/Text/{path}@3x.png"
    else:
        digest = ICONS[name]
        url += f"Resources/Animations/Tab{name}.json"
    for attempt in range(3):
        try:
            with urlopen(url, timeout=25) as response:
                data = response.read(100000)
            break
        except (URLError, TimeoutError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
    if sha256(data).hexdigest() != digest or (name not in INPUT and not json.loads(data)["layers"]):
        raise ValueError(f"Unexpected iOS asset: {name}")
    if name in MOTION:
        animation = json.loads(data)
        # Several 3s exports have no keys past frame 29. Skip their static tail.
        if name.startswith("swipe_") and animation["op"] == 180:
            animation["op"] = 32
            data = json.dumps(animation, separators=(",", ":")).encode()
    return data


def day_theme(source, palette, log):
    # DefaultDayPresentationTheme.swift. Leave explicit user themes intact.
    colors = {k: (0xff0088ff if v == 0xff007aff else v) for k, v in palette.items()}
    for value, keys in {
        0xff0088ff: "glass_tabSelected glass_tabSelectedText chat_messagePanelCursor chats_actionBackground chat_messagePanelVoiceBackground chats_actionMessage",
        0xff959595: "glass_tabUnselected",
        0xffefeff4: "windowBackgroundGray",
        0xff35c759: "switchTrackChecked switchTrackBlueChecked",
        0xffe9e9ea: "switchTrack",
        0xff8e8e93: "chats_message_threeLines",
        0xff000000: "chats_nameMessage_threeLines",
        0xff00b12c: "chats_secretName chats_secretIcon",
        0xffb6b6bb: "chats_pinnedIcon",
        0xffffffff: "chat_outSentCheckSelected chat_outSentCheckReadSelected chat_outReplyNameText chat_outReplyMessageText chat_outForwardedNameText chat_outReplyLine chat_outViaBotNameText chat_outSiteNameText chat_outPreviewInstantText",
        0xeeffffff: "chat_outTimeSelectedText chat_outReplyMediaMessageText chat_outReplyMediaMessageSelectedText",
    }.items():
        colors.update({"key_" + k: value for k in keys.split()})
    colors.update({
        "key_player_actionBarTitle": 0xff000000, "key_player_actionBarSubtitle": 0xff8e8e93,
        "key_player_button": 0xff141416, "key_player_buttonActive": 0xff0088ff,
        "key_player_time": 0xff8e8e93, "key_player_progress": 0xff0088ff,
        "key_player_progressCachedBackground": 0xffc7c7cc, "key_player_progressBackground": 0xffe5e5ea,
        "key_dialogSwipeRemove": 0xffff3b30, "key_chats_archiveBackground": 0xff8e8e93,
        "key_chats_archivePinBackground": 0xff8e8e93,
    })
    found = set()

    def replace(match):
        key = match[2]
        if key not in colors:
            return match[0]
        found.add(key)
        return match[1] + f"0x{colors[key]:08X};"

    source = re.sub(r"(defaultColors\[(key_\w+)\]\s*=\s*)[^;\n]+;", replace, source)
    required = {"key_chat_outBubble", "key_glass_tabSelected", "key_chats_name", "key_chat_messageTextOut"}
    if required - found:
        raise ValueError(f"Missing Day colors: {required - found}")
    log(f"Day theme: {len(found)} assignments, absent: {sorted(colors.keys() - found)}")
    # The Android default table leaves the optional gradient unset.
    marker = "defaultColors[key_chat_outBubble] = 0xFF0088FF;"
    if source.count(marker) != 1:
        raise ValueError("Day bubble assignment missing")
    if "defaultColors[key_chat_outBubbleGradient1]" not in source:
        source = source.replace(marker, marker + "\n        defaultColors[key_chat_outBubbleGradient1] = 0xFF57B2E0;")
    return source


# Exact replacements are intentional. Fail before writing when upstream moves.
EDITS = {
    "ui/Cells/TextSettingsCell": [
        ("textView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 16);", "textView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 17);"),
        ("valueTextView.setTextSize(AndroidUtilities.dp(16));", "valueTextView.setTextSize(AndroidUtilities.dp(17));"),
    ],
    "ui/Cells/TextCheckCell": [
        ("textView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 16);", "textView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 17);"),
    ],
    "ui/Components/ChatAvatarContainer": [
        ("titleTextView.setTextSize(18);", "titleTextView.setTextSize(17);"),
        ("animatedSubtitleTextView.setTextSize(dp(14));", "animatedSubtitleTextView.setTextSize(dp(13));"),
        ("subtitleTextView.setTextSize(14);", "subtitleTextView.setTextSize(13);"),
        ("titleTextView.setTextSizePx(dp(17.5f));", "titleTextView.setTextSizePx(dp(17));"),
        ("subtitleTextView.setTextSizePx(dp(13.5f));", "subtitleTextView.setTextSizePx(dp(13));"),
        ("titleTextLargerCopyView.setTextSizePx(dp(glassMode ? 17.5f : 18));", "titleTextLargerCopyView.setTextSizePx(dp(17));"),
        ("subtitleTextLargerCopyView.setTextSizePx(dp(glassMode ? 13.5f : 14));", "subtitleTextLargerCopyView.setTextSizePx(dp(13));"),
    ],
    "ui/ActionBar/ActionBarMenuItem": [
        ("searchField.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 18);", "searchField.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 17);"),
    ],
    "ui/Components/FragmentSearchField": [
        ("editText.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 15);", "editText.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 17);"),
        ("changeBounds.setDuration(150);", "changeBounds.setDuration(250);"),
        ("}.setDuration(150)).addTransition(changeBounds);", "}.setDuration(250)).addTransition(changeBounds);"),
    ],
    "ui/ActionBar/BottomSheet": [
        ("currentSheetAnimation.setDuration(cellType == Builder.CELL_TYPE_CALL ? 330 : 180);",
         "currentSheetAnimation.setDuration(cellType == Builder.CELL_TYPE_CALL ? 330 : 260);"),
    ],
    "ui/ActionBar/ActionBarLayout": [
        ("float duration = preview && open ? 190.0f : 150.0f;",
         "float duration = preview ? (open ? 190f : 150f) : (open ? 360f : 310f);"),
        ("interpolated = decelerateInterpolator.getInterpolation(animationProgress);",
         "interpolated = CubicBezierInterpolator.EASE_OUT_QUINT.getInterpolation(animationProgress);"),
        ("containerView.setAlpha(clampedInterpolated);",
         "containerView.setAlpha(preview ? clampedInterpolated : 1f);"),
        ("containerViewBack.setAlpha(clampedReverseInterpolated);",
         "containerViewBack.setAlpha(preview ? clampedReverseInterpolated : 1f);"),
        ("containerView.setTranslationX(dp(48) * (1.0f - interpolated));",
         """containerView.setTranslationX(getWidth() * (1f - interpolated));
                        containerViewBack.setTranslationX(-getWidth() * 0.28f * interpolated);"""),
        ("containerViewBack.setTranslationX(dp(48) * interpolated);",
         """containerViewBack.setTranslationX(getWidth() * interpolated);
                        containerView.setTranslationX(-getWidth() * 0.28f * (1f - interpolated));"""),
        ("containerView.setTranslationX(48.0f);", "containerView.setTranslationX(getWidth());"),
        ("containerViewBack.setScaleY(1.0f);\n    }\n\n    public BaseFragment getLastFragment()",
         """containerViewBack.setScaleY(1.0f);
        containerView.setTranslationX(0f);
        containerViewBack.setTranslationX(0f);
    }

    public BaseFragment getLastFragment()"""),
    ],
    "ui/ActionBar/BackDrawable": [
        ("canvas.drawLine(AndroidUtilities.dp(AndroidUtilities.lerp(-6.75f, -8f, rotation)), 0, AndroidUtilities.dp(8) - (paint.getStrokeWidth() / 2f) * (1f - rotation), 0, paint);",
         """// Grow the horizontal stroke only when morphing to the close icon.
        if (rotation > 0f) {
            canvas.drawLine(-AndroidUtilities.dpf2(8f) * rotation, 0,
                AndroidUtilities.dpf2(8f) * rotation, 0, paint);
        }"""),
        ("AndroidUtilities.lerp(-7f - 0.25f, 0f, rotation)", "AndroidUtilities.lerp(-4f, 0f, rotation)"),
        ("float endXDiff = 0;", "float endXDiff = AndroidUtilities.dpf2(4f) * (1f - rotation);"),
        ("AndroidUtilities.lerp(7f, 8f, rotation)", "AndroidUtilities.lerp(9f, 8f, rotation)"),
    ],
    "ui/MainTabsLayout": [
        ("PASS_TEXT_SIZES_DP = {12f, 12f, 10f}", "PASS_TEXT_SIZES_DP = {10f, 10f, 10f}"),
        ("CubicBezierInterpolator.EASE_OUT_QUINT, 380", "CubicBezierInterpolator.EASE_OUT_QUINT, 400"),
    ],
    "ui/DialogsActivity": [("int MAIN_TABS_HEIGHT = 56;", "int MAIN_TABS_HEIGHT = 60;")],
    "ui/MainTabsActivity": [
        ("tabsView.setMaxWidth(dp(328 +", "tabsView.setMaxWidth(dp(360 +"),
    ],
    "ui/Components/glass/GlassTabView": [
        ("tab.tabAnimation = tabAnimation;\n        tab.textView.setText(LocaleController.getString(stringRes));\n        tab.checkPlayAnimation(false);\n        tab.imageView.setLayoutParams(LayoutHelper.createFrame(24, 24, Gravity.CENTER_HORIZONTAL | Gravity.TOP, 0, 4, 0, 0));",
         """tab.tabAnimation = tabAnimation;
        tab.textView.setText(LocaleController.getString(stringRes));
        tab.checkPlayAnimation(false);
        tab.imageView.setLayoutParams(LayoutHelper.createFrame(28, 28, Gravity.CENTER_HORIZONTAL | Gravity.TOP, 0, 2, 0, 0));
        tab.textView.setTranslationY(dp(2));"""),
        ("tab.addView(backupImageView, LayoutHelper.createFrame(22, 22, Gravity.CENTER_HORIZONTAL | Gravity.TOP, 0, 5, 0, 0));",
         """tab.addView(backupImageView, LayoutHelper.createFrame(24, 24, Gravity.CENTER_HORIZONTAL | Gravity.TOP, 0, 4, 0, 0));
        tab.textView.setTranslationY(dp(2));"""),
        ("isSelectedAnimator.setValue(selected, animated);",
         """if (animated && selected && !isSelectedAnimator.getValue() && getParent() instanceof org.telegram.ui.MainTabsLayout) {
            final android.view.View icon = backupImageView != null ? backupImageView : imageView;
            icon.animate().cancel();
            icon.setScaleX(0.83f);
            icon.setScaleY(0.83f);
            icon.animate().scaleX(1f).scaleY(1f).setDuration(400)
                .setInterpolator(new android.view.animation.OvershootInterpolator(1.55f)).start();
        }
        isSelectedAnimator.setValue(selected, animated);"""),
        ("paintCounterBackground.setColor(ColorUtils.blendARGB(Theme.getColor(Theme.key_telegram_color),",
         "paintCounterBackground.setColor(ColorUtils.blendARGB(getParent() instanceof org.telegram.ui.MainTabsLayout ? 0xFFFF3B30 : Theme.getColor(Theme.key_telegram_color),"),
    ],
    "ui/Components/blur3/drawable/color/impl/BlurredBackgroundProviderImpl": [
        ("? 0.85f : 0.76f;\n                final int colorBg = Theme.getColor(Theme.key_windowBackgroundWhite, r);\n                final int colorTarget = Theme.getColor(Theme.key_glass_targetMainTabs, r);",
         """? 0.64f : 0.76f;
                final int colorBg = Theme.getColor(Theme.key_windowBackgroundWhite, r);
                final int colorTarget = Theme.getColor(Theme.key_glass_targetMainTabs, r);"""),
    ],
    "ui/Components/Switch": [
        ("checkAnimator.setDuration(200);", "checkAnimator.setDuration(260);"),
        ("int width = AndroidUtilities.dp(31);", "int width = AndroidUtilities.dp(37);"),
        ("int tx = x + AndroidUtilities.dp(7) +", "int tx = x + AndroidUtilities.dp(10) +"),
        ("rectF.set(x, y, x + width, y + AndroidUtilities.dpf2(14));",
         "rectF.set(x, ty - AndroidUtilities.dpf2(10), x + width, ty + AndroidUtilities.dpf2(10));"),
        ("canvasToDraw.drawRoundRect(rectF, AndroidUtilities.dpf2(7), AndroidUtilities.dpf2(7), paint);",
         "canvasToDraw.drawRoundRect(rectF, AndroidUtilities.dpf2(10), AndroidUtilities.dpf2(10), paint);"),
    ],
    "ui/Cells/DialogCell": [
        (f"dialogs_{name}Paint[1].setTextSize(dp(16));", f"dialogs_{name}Paint[1].setTextSize(dp(17));")
        for name in ("name", "nameEncrypted")
    ],
    "ui/Components/ChatActivityEnterView": [
        ("attachButton.setImageResource(R.drawable.msg_input_attach2);", "attachButton.setImageResource(R.drawable.ios_attach);"),
        ("micDrawable = getResources().getDrawable(R.drawable.input_mic).mutate();", "micDrawable = getResources().getDrawable(R.drawable.ios_mic).mutate();"),
        ("vidDrawable = getResources().getDrawable(R.drawable.input_video).mutate();", "vidDrawable = getResources().getDrawable(R.drawable.ios_video).mutate();"),
        ("messageEditText.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 18);",
         "messageEditText.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 17);"),
    ],
    "messenger/SharedConfig": [
        ('preferences.getBoolean("useThreeLinesLayout", false)', 'preferences.getBoolean("useThreeLinesLayout", true)'),
        ('preferences.getInt("bubbleRadius", 17)', 'preferences.getInt("bubbleRadius", 16)'),
    ],
}


def apply(root, palette, log):
    main = Path(root) / "TMessagesProj/src/main"
    java = main / "java/org/telegram"
    theme = java / "ui/ActionBar/ThemeColors.java"
    changes = {theme: day_theme(theme.read_text(), palette, log)}
    for name, edits in EDITS.items():
        path = java / (name + ".java")
        source = path.read_text()
        for old, new in edits:
            if source.count(old) != 1:
                raise ValueError(f"Check Telegram source version: {name}: {old[:65]}")
            source = source.replace(old, new)
        changes[path] = source
    import ios_motion
    ios_motion.apply(main, changes)
    from concurrent.futures import ThreadPoolExecutor
    names = list(ICONS) + list(INPUT) + list(MOTION)
    with ThreadPoolExecutor(max_workers=5) as pool:
        assets = dict(zip(names, pool.map(icon, names)))
    images = {name: assets[name] for name in INPUT}
    icons = {name: assets[name] for name in ICONS}
    for name, (source, _) in MOTION.items():
        (main / f"res/raw/{name}.json").write_bytes(assets[name])
        log(f"Telegram-iOS {REV}: {source} -> {name}.json")
    drawable = main / "res/drawable-xxhdpi"
    drawable.mkdir(exist_ok=True)
    for name, data in images.items():
        (drawable / (name + ".png")).write_bytes(data)
        log(f"Telegram-iOS {REV}: {name}.png")
    for path, source in changes.items():
        path.write_text(source)
        log(f"UI: {path.name}")
    for name, data in icons.items():
        path = main / f"res/raw/tab_{name.lower()}.json"
        path.write_bytes(data)
        log(f"Telegram-iOS {REV}: Tab{name} -> {path.name}")
