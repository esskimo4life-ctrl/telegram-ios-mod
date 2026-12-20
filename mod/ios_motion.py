"""Second pass for DrKLO 4a0740dc. Coordinates follow Telegram-iOS 4334a025:
TelegramRootController, PeerInfoHeaderNode and OverlayAudioPlayerControlsNode.
Keep Android callbacks, theme providers, permissions and accessibility delegates.
"""


def edit(source, before, after, count=1):
    if source.count(before) != count:
        raise ValueError(f"Expected {count} matches for {before[:70]!r}, got {source.count(before)}")
    return source.replace(before, after)


def block(source, start, end, replacement):
    i = source.index(start)
    j = source.index(end, i + len(start))
    return source[:i] + replacement + source[j:]


def tabs(s):
    s = block(s, "    /**\n     * The first two pages follow", "    private static final int POSITION_PROFILE", """    // Fixed slots keep Chats and its back stack in place when account flags change.
    private int positionChats() { return 2; }
    private int positionNewsOrContacts() { return 0; }
    private static final int POSITION_CALLS_OR_SETTINGS = 1;
""")
    s = block(s, "    /** The tabs left to right:", "    private int indexToPosition", """    private static final int[] TABS_ORDER = {
        INDEX_NEWS, INDEX_CONTACTS, INDEX_CALLS, INDEX_SETTINGS, INDEX_CHATS, INDEX_PROFILE
    };

""")
    s = block(s, "            // Chats and the page that was News", "            replaceFragmentAtPosition[positionNewsOrContacts()]", "")
    s = edit(s, "News moves Chats: the position is the one now", "Resolve the tapped slot")
    return s


def profile(s):
    for old, new in [
        ("lerp(96 / 42f, 138 / 42f", "lerp(100 / 42f, 138 / 42f"),
        ("lerp(42, 96, diff)", "lerp(42, 100, diff)"),
        ("lerp(intoSize, 96, diff)", "lerp(intoSize, 100, diff)"),
        ("playProfileAnimation == 2 ? 250 : 180", "playProfileAnimation == 2 ? 420 : 340"),
        ("playProfileAnimation == 2 ? CubicBezierInterpolator.DEFAULT : new DecelerateInterpolator()", "CubicBezierInterpolator.EASE_OUT_QUINT"),
        ("(1f - value) * 1.3f * 250f", "(1f - value) * 420f"),
        ("expandAnimator.setDuration((long) ((1f - value) * 250f / durationFactor", "expandAnimator.setDuration((long) ((1f - value) * 360f / durationFactor"),
        ("expandAnimator.setDuration((long) (value * 250f / durationFactor)", "expandAnimator.setDuration((long) (value * 320f / durationFactor)"),
        ("avatarAnimation.setDuration(180);", "avatarAnimation.setDuration(320);"),
        ("simpleActionBar.setMenuGlassStroke(false);", "simpleActionBar.setMenuGlassStroke(true);"),
    ]:
        s = edit(s, old, new)
    return s


def actions(s):
    # A 74dp slot includes 8dp above and below the 58dp surface.
    for old, new in [
        ("xpadding = dpf2(14);", "xpadding = dpf2(16);"),
        ("ypadding = dpf2(12);", "ypadding = dpf2(8);"),
        ("new Text(cs, 11, AndroidUtilities.bold())", "new Text(cs, 12, AndroidUtilities.bold())"),
        ("return bounce.getScale(0.04f);", "return bounce.getScale(0.085f);"),
        ("return dp(16);", "return dp(18);"),
        ("final int textColor = ColorUtils.blendARGB(Color.BLACK, Color.WHITE, useFilledWhiteIcon);",
         "final int textColor = ColorUtils.blendARGB(0xff007aff, Color.WHITE, useFilledWhiteIcon);"),
        ("(w - betweenPadding * (activeCount - 1) - xpadding * 2f) / activeCount",
         "(w - betweenPadding * (activeCount - 1) - xpadding * 2f) / Math.max(1, activeCount)"),
    ]:
        s = edit(s, old, new)
    return s


# Directional highlight and a weak opposite reflection. The same signed distance
# and surface normal drive both refraction and light. No second backdrop capture.
RIM = """  half4 base = srcOver(half4(foreground_color_premultiplied), img.eval(uv));
  half edge = 1.0 - smoothstep(0.0, max(0.65, thickness * 0.31), -sd);
  half facing = dot(normal.xy, half2(-0.48, -0.877));
  half light = max(facing, 0.0);
  half bounceLight = max(-facing, 0.0);
  half shine = edge * (0.04 + 0.39 * light * light + 0.16 * bounceLight * bounceLight);
  half3 shaded = base.rgb * (1.0 - 0.09 * edge * (1.0 - abs(facing)));
  return half4(mix(shaded, half3(base.a), shine), base.a);"""


def lens(s):
    s = edit(s, "  return srcOver(half4(foreground_color_premultiplied), img.eval(uv));", RIM)
    return edit(s, "refract_length * refract_intensity;", "refract_length * refract_intensity * (1.0 + 0.17 * n_cos2);")


def surfaces(s):
    # Keep solid surfaces for disabled blur. Preserve the target-color solver.
    for name in ("mainTabs", "topPanel", "topPanelTabs", "bottomPanelChatActivity", "topPanelChatActivity", "simpleActionBar"):
        i = s.index("public static BlurredBackgroundProvider " + name + "(")
        j = s.index("\n    }", i)
        section = s[i:j]
        for opacity in ("0.64f", "0.85f"):
            section = section.replace("FLAG_LIQUID_GLASS) ? " + opacity + " : 0.76f",
                                      "FLAG_LIQUID_GLASS) ? (isDark ? 0.68f : 0.58f) : 0.76f")
        section = section.replace("0x11000000, 0x06FFFFFF", "0xACFFFFFF, 0x47FFFFFF")
        section = section.replace("0x20000000, 0x11FFFFFF", "0x18000000, 0x1AFFFFFF")
        section = section.replace("dpf2(2.667f), 0, dpf2(0.85f)", "dpf2(5.5f), 0, dpf2(1.5f)")
        s = s[:i] + section + s[j:]
    return s.replace("isDark ? 0.85f : 0.825f", "isDark ? 0.76f : 0.70f")


def player(s):
    s = edit(s, "179 + ", "190 + ", 10)
    s = edit(s, "playerLayout.getVisibility() == View.VISIBLE ? dp(150)", "playerLayout.getVisibility() == View.VISIBLE ? dp(161)")
    s = block(s, "                final int padding = (b != null", "                if (blurredView.getTag()", """                // Keep text anchored while a thumbnail is resolved.
                setBackgroundResource(b == null ? R.drawable.ios_album_placeholder : 0);
""")
    s = edit(s, "playerLayout.addView(coverContainer, LayoutHelper.createFrame(44, 44, Gravity.TOP | Gravity.RIGHT, 0, 20, 20, 0));",
             """coverContainer.setBackgroundResource(R.drawable.ios_album_placeholder);
        playerLayout.addView(coverContainer, LayoutHelper.createFrame(46, 46, Gravity.TOP | Gravity.LEFT, 16, 18, 0, 0));""")
    for old, new in [
        ("Gravity.TOP | Gravity.LEFT, 20, 20, 20, 0));", "Gravity.TOP | Gravity.LEFT, 69, 20, 16, 0));"),
        ("Gravity.TOP | Gravity.LEFT, 14, 47, 20, 0));", "Gravity.TOP | Gravity.LEFT, 63, 43, 16, 0));"),
        ("textView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 13);", "textView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 15);"),
        ("imageViews[i].setRoundRadius(dp(4));", "imageViews[i].setRoundRadius(dp(10));"),
        ("bigAlbumConver.setRoundRadius(dp(8));", "bigAlbumConver.setRoundRadius(dp(18));"),
        ("Gravity.TOP | Gravity.LEFT, 5, 67, 5, 0", "Gravity.TOP | Gravity.LEFT, 9, 62, 9, 0"),
        ("Gravity.TOP | Gravity.LEFT, 21, 90, 21, 0", "Gravity.TOP | Gravity.LEFT, 25, 83, 25, 0"),
        ("Gravity.TOP | Gravity.LEFT, 20, 98, 0, 0", "Gravity.TOP | Gravity.LEFT, 25, 94, 0, 0"),
        ("Gravity.TOP | Gravity.RIGHT, 0, 96, 20, 0", "Gravity.TOP | Gravity.RIGHT, 0, 93, 25, 0"),
        ("Gravity.TOP | Gravity.RIGHT, 0, 86, 20, 0", "Gravity.TOP | Gravity.RIGHT, 0, 83, 25, 0"),
        ("new PlayPauseDrawable(28)", "new PlayPauseDrawable(34)"),
        ("expandAnimator.setDuration(125);", "expandAnimator.setDuration(240);"),
        ("collapseAnimator.setDuration(125);", "collapseAnimator.setDuration(190);"),
        ("seekBarView.setLineWidth(4);", "seekBarView.setLineWidth(5);"),
        ("Gravity.TOP | Gravity.LEFT, 0, 111, 0, 0", "Gravity.TOP | Gravity.LEFT, 0, 112, 0, 0"),
    ]:
        s = edit(s, old, new)
    s = block(s, "                int dist = ((right - left) - dp(8 + 48 * 5))", "            }\n        };\n        playerLayout.addView(bottomView", """                final int width = right - left;
                final int size = Math.min(dp(64), Math.max(1, (width - dp(8)) / 5));
                final int outer = (width - size) / 2 - dp(4);
                final int inner = Math.max(size, Math.min(outer - size, (Math.min(width - dp(152), dp(320)) - size) / 2));
                for (int a = 0; a < buttons.length; ++a) {
                    int offset = a == 2 ? 0 : (a == 0 || a == 4 ? outer : inner);
                    int x = (width - size) / 2 + (a < 2 ? -offset : offset);
                    int y = (bottom - top - size) / 2;
                    buttons[a].layout(x, y, x + size, y + size);
                }
            }

            @Override
            protected void onMeasure(int widthSpec, int heightSpec) {
                super.onMeasure(widthSpec, heightSpec);
                int size = Math.min(dp(64), Math.max(1, (getMeasuredWidth() - dp(8)) / 5));
                int spec = MeasureSpec.makeMeasureSpec(size, MeasureSpec.EXACTLY);
                for (View button : buttons) button.measure(spec, spec);
""")
    s = edit(s, "optionsButton.setShowedFromBottom(true);", """optionsButton.setShowedFromBottom(true);
        // Animate the visual state without consuming click, scrub or hold events.
        for (View button : buttons) {
            android.animation.StateListAnimator states = new android.animation.StateListAnimator();
            for (boolean pressed : new boolean[]{true, false}) {
                float factor = pressed ? 0.84f : 1f;
                android.animation.ObjectAnimator zoom = android.animation.ObjectAnimator.ofPropertyValuesHolder(button,
                    android.animation.PropertyValuesHolder.ofFloat(View.SCALE_X, factor),
                    android.animation.PropertyValuesHolder.ofFloat(View.SCALE_Y, factor));
                zoom.setDuration(pressed ? 95 : 315);
                if (!pressed) zoom.setInterpolator(new android.view.animation.OvershootInterpolator(1.25f));
                states.addState(pressed ? new int[]{android.R.attr.state_pressed} : new int[0], zoom);
            }
            button.setStateListAnimator(states);
        }""")
    s = edit(s, "    private void showAlbumCover(boolean show, boolean animated) {", """    private void animateCoverFromTile(boolean expand) {
        int[] tile = new int[2], parent = new int[2];
        coverContainer.getLocationInWindow(tile);
        blurredView.getLocationInWindow(parent);
        float dx = tile[0] + coverContainer.getWidth() / 2f - parent[0] - blurredView.getWidth() / 2f;
        float dy = tile[1] + coverContainer.getHeight() / 2f - parent[1] - blurredView.getHeight() / 2f;
        float scale = coverContainer.getWidth() / (float) Math.max(1, Math.min(bigAlbumConver.getWidth(), bigAlbumConver.getHeight()));
        scale = Math.min(1f, Math.max(0.04f, scale));
        bigAlbumConver.animate().cancel();
        if (expand) {
            bigAlbumConver.setTranslationX(dx);
            bigAlbumConver.setTranslationY(dy);
            bigAlbumConver.setScaleX(scale);
            bigAlbumConver.setScaleY(scale);
        }
        bigAlbumConver.animate().translationX(expand ? 0f : dx).translationY(expand ? 0f : dy)
            .scaleX(expand ? 1f : scale).scaleY(expand ? 1f : scale)
            .setDuration(expand ? 390 : 275).setInterpolator(CubicBezierInterpolator.EASE_OUT_QUINT).start();
    }

    private void showAlbumCover(boolean show, boolean animated) {""")
    s = edit(s, "bigAlbumConver.animate().scaleX(1f).scaleY(1f).setDuration(180).start();", "animateCoverFromTile(true);")
    s = edit(s, "bigAlbumConver.animate().scaleX(0.9f).scaleY(0.9f).setDuration(180).start();", "animateCoverFromTile(false);")
    s = edit(s, "blurredView.animate().alpha(0.0f).setDuration(180)", "blurredView.animate().alpha(0.0f).setDuration(275)")
    return s


def apply(main, changes):
    java = main / "java/org/telegram"

    def patch(name, function):
        p = java / (name + ".java")
        changes[p] = function(changes[p] if p in changes else p.read_text())

    patch("ui/MainTabsActivity", tabs)
    patch("ui/Components/ChatActivityEnterViewAnimatedIconView", composer)
    patch("ui/Cells/DialogCell", swipes)
    patch("ui/recyclerview/ChatListItemAnimator", chat_motion)
    patch("ui/TextMessageEnterTransition", lambda s: edit(s, "float progressX = CubicBezierInterpolator.EASE_OUT.getInterpolation(p2);", "float progressX = 0.7f * progress + 0.3f * p2;"))
    patch("messenger/UserConfig", lambda s: edit(s, 'getBoolean("showCallsTab", false)', 'getBoolean("showCallsTab", true)'))
    patch("messenger/SharedConfig", lambda s: edit(s, 'getBoolean("profileNewDesign", false)', 'getBoolean("profileNewDesign", true)'))
    patch("messenger/LiteMode", lambda s: edit(s, '        value = preferences.getInt("lite_mode6", defaultValue);', """        if (android.os.Build.VERSION.SDK_INT >= 33 && !preferences.contains("chatBlur")
                && !preferences.contains("lite_mode") && !preferences.contains("light_mode")
                && !preferences.contains("lite_mode2") && !preferences.contains("lite_mode3")
                && !preferences.contains("lite_mode4") && !preferences.contains("lite_mode5")) {
            defaultValue |= FLAG_LIQUID_GLASS | FLAG_CHAT_BLUR;
        }
        value = preferences.getInt("lite_mode6", defaultValue);"""))
    patch("ui/ProfileActivity", profile)
    patch("ui/Components/ProfileActionsView", actions)
    patch("ui/Components/AudioPlayerAlert", player)
    install_glyphs(main, changes, patch)
    patch("ui/Components/blur3/drawable/color/impl/BlurredBackgroundProviderImpl", surfaces)
    patch("ui/Components/ReactionsContainerLayout", lambda s: edit(edit(s,
        "TRANSITION_PROGRESS_VALUE, 0f, 1f).setDuration(250)", "TRANSITION_PROGRESS_VALUE, 0f, 1f).setDuration(365)", 2),
        "new OvershootInterpolator(0.5f)", "new OvershootInterpolator(0.94f)", 2))
    patch("ui/ActionBar/ActionBarMenuSubItem", lambda s: edit(edit(s,
        "private int itemHeight = 48;", "private int itemHeight = 44;"),
        "textView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 16);", "textView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 17);"))
    patch("ui/ActionBar/ActionBarPopupWindow", lambda s: edit(s,
        "windowAnimatorSet.setDuration(150 + 16 * visibleCount);",
        """windowAnimatorSet.setInterpolator(org.telegram.ui.Components.CubicBezierInterpolator.EASE_OUT_QUINT);
        windowAnimatorSet.setDuration(Math.min(380, 290 + 9 * visibleCount));""", 2))
    patch("ui/Components/ChatActivityEnterView", lambda s: edit(s,
        "runningAnimation.setDuration(220);", "runningAnimation.setDuration(310);", 2))
    for name in ["liquid_glass_shader", "liquid_glass_arrow_shader"]:
        p = main / ("res/raw/" + name + ".agsl")
        changes[p] = lens(p.read_text())
    changes[main / "res/drawable/ios_album_placeholder.xml"] = """<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="46dp" android:height="46dp" android:viewportWidth="46" android:viewportHeight="46">
    <path android:fillColor="#308E8E93" android:pathData="M10,0 H36 Q46,0 46,10 V36 Q46,46 36,46 H10 Q0,46 0,36 V10 Q0,0 10,0 Z"/>
    <path android:fillColor="#FF8E8E93" android:pathData="M17,15 L32,12 V28 C32,34 23,34 23,30 Q23,26 30,26 V18 L19,20 V31 C19,37 10,37 10,33 Q10,29 17,29 Z"/>
</vector>
"""


def composer(s):
    # Independent iOS timelines each run from frame 0 to the last frame.
    s = edit(s, "State.VOICE, State.VIDEO, R.raw.voice_and_video", "State.VOICE, State.VIDEO, R.raw.ios_mic_to_video")
    s = edit(s, "State.VIDEO, State.VOICE, R.raw.voice_and_video", "State.VIDEO, State.VOICE, R.raw.ios_video_to_mic")
    s = edit(s, "drawable.setProgress(state == State.VOICE ? 0.5f : 0, false);", "drawable.setProgress(0, false);")
    return block(s, "            if (transitState == TransitState.VIDEO_TO_VOICE)", "            drawable.setAutoRepeat(0);",
                 "            drawable.setProgress(0, false);\n")


def swipes(s):
    # Keep the existing swipe thresholds and callbacks. Change only the reveal.
    for action, color in [("Mute", "FF9500"), ("Unmute", "FF9500"), ("Pin", "0088FF"),
                          ("Unpin", "0088FF"), ("Read", "0088FF"), ("Unread", "0088FF")]:
        marker = "translationDrawable = Theme.dialogs_swipe" + action + "Drawable;"
        s = edit(s, marker, marker + "\n                            backgroundColor = revealBackgroundColor = 0xFF" + color + ";")
    return edit(s, "translationDrawable = Theme.dialogs_swipeDeleteDrawable;",
                "revealBackgroundColor = backgroundColor;\n                        translationDrawable = Theme.dialogs_swipeDeleteDrawable;")


def chat_motion(s):
    s = edit(s, "public static final long DEFAULT_DURATION = 250;", "public static final long DEFAULT_DURATION = 340;")
    return edit(s, "new CubicBezierInterpolator(0.19919472913616398, 0.010644531250000006, 0.27920937042459737, 0.91025390625)",
                "new CubicBezierInterpolator(0.22, 0.72, 0.20, 1.0)")


def settings(s):
    # Leave the mini variants used outside the full settings page alone.
    i = s.index("public static class SettingCell extends LinearLayout")
    j = s.index("public static class Background extends Drawable", i)
    cell = s[i:j]
    cell = edit(cell, "            this.mini = mini;", """            this.mini = mini;
            if (!mini) {
                int inset = dp(18);
                setPadding(LocaleController.isRTL ? inset : 0, 0, LocaleController.isRTL ? 0 : inset, 0);
                chevron.setStyle(Paint.Style.STROKE);
                chevron.setStrokeCap(Paint.Cap.ROUND);
                chevron.setStrokeJoin(Paint.Join.ROUND);
                chevron.setStrokeWidth(AndroidUtilities.dpf2(1.85f));
            }""")
    cell = edit(cell, "        private boolean twoLines;", """        private boolean twoLines;
        private final Paint chevron = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final android.graphics.Path arrow = new android.graphics.Path();

        @Override
        protected void dispatchDraw(Canvas canvas) {
            super.dispatchDraw(canvas);
            if (mini || iconLayout.getVisibility() != View.VISIBLE) return;
            float sign = LocaleController.isRTL ? -1f : 1f;
            float x = LocaleController.isRTL ? dp(16) : getWidth() - dp(16);
            float y = getHeight() * .5f;
            chevron.setColor(Theme.multAlpha(Theme.getColor(Theme.key_windowBackgroundWhiteGrayText, resourcesProvider), .58f));
            arrow.rewind();
            arrow.moveTo(x - sign * dp(5), y - dp(5));
            arrow.lineTo(x, y);
            arrow.lineTo(x - sign * dp(5), y + dp(5));
            canvas.drawPath(arrow, chevron);
        }""")
    cell = edit(cell, "titleView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 16);",
                """titleView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, mini ? 16 : 17);
            titleView.setSingleLine();
            titleView.setEllipsize(TextUtils.TruncateAt.END);""")
    cell = edit(cell, "valueView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, 16);",
                """valueView.setTextSize(TypedValue.COMPLEX_UNIT_DIP, mini ? 16 : 17);
            valueView.setSingleLine();
            valueView.setEllipsize(TextUtils.TruncateAt.END);""")
    cell = edit(cell, "valueView.setTextColor(Theme.getColor(Theme.key_windowBackgroundWhiteBlueText, resourcesProvider));",
                "valueView.setTextColor(Theme.getColor(mini ? Theme.key_windowBackgroundWhiteBlueText : Theme.key_windowBackgroundWhiteGrayText, resourcesProvider));")
    cell = edit(cell, "mini ? 12 : 18", "mini ? 12 : 13", 2)
    cell = edit(cell, "mini ? 9 : 18", "mini ? 9 : 16", 2)
    cell = edit(cell, "mini ? 44 : twoLines ? 60 : 50", "mini ? 44 : twoLines ? 60 : 44")
    cell = edit(cell, "            super.onMeasure(", """            valueView.setMaxWidth(MeasureSpec.getSize(widthMeasureSpec) / 3);
            super.onMeasure(""")
    s = s[:i] + cell + s[j:]
    s = edit(s, "                ((SettingCell) view).set(", """                boolean compact = item.id > 0 && item.id <= 9 && item.object == null;
                view.setContentDescription(compact && !TextUtils.isEmpty(item.subtext)
                    ? TextUtils.concat(item.text, ", ", item.subtext) : null);
                ((SettingCell) view).set(""")
    s = edit(s, "                    item.subtext,\n                    item.textValue", "                    compact ? null : item.subtext,\n                    item.textValue")
    return s


def install_glyphs(main, changes, patch):
    from pathlib import Path
    import json
    import base64
    pack = json.loads(Path(__file__).with_name("ios_glyphs.json").read_text())
    for name, entry in pack["icons"].items():
        data = base64.b64decode(entry["png"], validate=True)
        if not data.startswith(b"\x89PNG\r\n\x1a\n") or not name.isalnum():
            raise ValueError("Invalid glyph: " + name)
        (main / f"res/drawable-xxhdpi/ios_{name}.png").write_bytes(data)

    def profile_icons(s):
        for name in ("message", "mute", "unmute", "call", "video", "member", "stop"):
            key = "addmember" if name == "member" else name
            for variant in ("filled", "outline"):
                s = edit(s, f"R.drawable.{variant}_profile_{name}_24", "R.drawable.ios_" + key, 2 if name == "message" else 1)
        s = edit(s, "R.drawable.leave, R.drawable.leave", "R.drawable.ios_leave, R.drawable.ios_leave")
        s = edit(s, "R.drawable.live_stream, R.drawable.live_stream", "R.drawable.ios_voicechat, R.drawable.ios_voicechat", 2)
        # The animated notification glyph is tintable in both modes.
        return block(s, "                if (action.key == KEY_NOTIFICATION) {\n                    drawActionDrawable", "            } else {\n                drawActionDrawable(canvas, action.drawableOutline", "                drawActionDrawable(canvas, action.drawableAnimated, alpha);\n")

    def audio_icons(s):
        for old, new in (("repeatall", "repeat"), ("repeatone", "repeatone"), ("shuffle", "orderrandom"), ("order", "orderreverse")):
            s = edit(s, "R.drawable.player_new_" + old, "R.drawable.ios_" + new, 2)
        return edit(s, "R.drawable.msg_shareout, getString(R.string.ShareFile)", "R.drawable.ios_share, getString(R.string.ShareFile)", 2)

    patch("ui/Components/ProfileActionsView", profile_icons)
    patch("ui/Components/AudioPlayerAlert", audio_icons)
    patch("ui/DialogsActivity", lambda s: edit(s, "floatingButton3.setImageResource(R.drawable.filled_fab_compose_32);",
        "floatingButton3.setImageResource(R.drawable.ios_compose);"))
    patch("ui/SettingsActivity", settings)
