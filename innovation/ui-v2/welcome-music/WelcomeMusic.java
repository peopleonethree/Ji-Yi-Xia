package com.todaytodo.app;

import android.app.Activity;
import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.media.AudioAttributes;
import android.media.MediaPlayer;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public final class WelcomeMusic {
    private static final String PREF = "welcome_music";
    private static final String TITLE = "归舟未至·第九版";
    private static final String ASSET = "guizhou-v9/1.wav";
    private static final String TAG = "WelcomeMusic";
    private static final ExecutorService WORK = Executors.newSingleThreadExecutor();
    private static final Handler MAIN = new Handler(Looper.getMainLooper());
    private static final Object LOCK = new Object();
    private static MediaPlayer player;
    private static View banner;
    private static int generation;

    private WelcomeMusic() {}

    private static boolean lab(Context c) {
        return "com.todaytodo.lab".equals(c.getPackageName());
    }

    private static boolean live(Activity a) {
        return a != null && !a.isFinishing() && !a.isDestroyed() && lab(a);
    }

    private static String version(Activity a) {
        try {
            return a.getPackageManager().getPackageInfo(a.getPackageName(), 0).versionName;
        } catch (Exception error) {
            return "";
        }
    }

    public static void first(Activity a) {
        if (!live(a)) return;
        String version = version(a);
        if (version == null || version.isEmpty()) return;
        SharedPreferences prefs = a.getSharedPreferences(PREF, 0);
        if (version.equals(prefs.getString("version", ""))) return;
        prefs.edit().putString("version", version).apply();
        Log.i(TAG, "first " + version);
        play(a);
    }

    public static void leave(Activity a) {
        stop();
    }

    private static void play(final Activity activity) {
        final int token;
        synchronized (LOCK) {
            token = ++generation;
        }
        showBanner(activity);
        final Context app = activity.getApplicationContext();
        final File file = new File(app.getFilesDir(), ASSET);
        WORK.execute(() -> {
            try {
                ensure(app, file);
            } catch (Exception error) {
                Log.w(TAG, "asset unavailable", error);
                MAIN.post(() -> abort(token));
                return;
            }
            MAIN.post(() -> begin(activity, token, file));
        });
    }

    private static void ensure(Context c, File file) throws IOException {
        if (file.isFile() && file.length() > 0) return;
        File dir = file.getParentFile();
        if (!dir.isDirectory() && !dir.mkdirs()) throw new IOException("music directory");
        File temp = new File(dir, file.getName() + ".tmp");
        try (InputStream in = c.getAssets().open(ASSET); OutputStream out = new FileOutputStream(temp)) {
            byte[] buffer = new byte[8192];
            for (int count; (count = in.read(buffer)) != -1;) out.write(buffer, 0, count);
        }
        if (!temp.renameTo(file)) {
            temp.delete();
            throw new IOException("music install");
        }
    }

    private static void begin(final Activity activity, final int token, File file) {
        synchronized (LOCK) {
            if (token != generation) return;
        }
        if (!live(activity)) {
            abort(token);
            return;
        }
        try {
            MediaPlayer created = new MediaPlayer();
            created.setAudioAttributes(new AudioAttributes.Builder()
                    .setUsage(AudioAttributes.USAGE_MEDIA)
                    .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build());
            created.setDataSource(file.getAbsolutePath());
            created.setOnPreparedListener(playing -> {
                synchronized (LOCK) {
                    if (token != generation) return;
                }
                if (!live(activity)) {
                    finish(token);
                    return;
                }
                playing.start();
                Log.i(TAG, "started " + TITLE);
            });
            created.setOnCompletionListener(playing -> {
                Log.i(TAG, "completed");
                finish(token);
            });
            created.setOnErrorListener((playing, what, extra) -> {
                Log.w(TAG, "player error " + what + "/" + extra);
                finish(token);
                return true;
            });
            synchronized (LOCK) {
                if (token != generation) {
                    created.release();
                    return;
                }
                player = created;
            }
            created.prepareAsync();
        } catch (Exception error) {
            Log.w(TAG, "playback unavailable", error);
            abort(token);
        }
    }

    private static void abort(int token) {
        finish(token);
    }

    private static void finish(int token) {
        MediaPlayer old;
        synchronized (LOCK) {
            if (token != generation) return;
            generation++;
            old = player;
            player = null;
        }
        if (old != null) {
            try { old.stop(); } catch (Exception ignored) {}
            old.release();
        }
        removeBanner();
    }

    private static void stop() {
        MediaPlayer old;
        boolean active;
        synchronized (LOCK) {
            generation++;
            old = player;
            active = banner != null;
            player = null;
        }
        if (old != null) {
            try { old.stop(); } catch (Exception ignored) {}
            old.release();
            Log.i(TAG, "stopped");
        } else if (active) {
            Log.i(TAG, "dismissed");
        }
        removeBanner();
    }

    private static void showBanner(Activity activity) {
        removeBanner();
        LinearLayout card = new LinearLayout(activity);
        card.setOrientation(LinearLayout.HORIZONTAL);
        card.setGravity(Gravity.CENTER_VERTICAL);
        card.setPadding(dp(activity, 16), dp(activity, 6), dp(activity, 8), dp(activity, 6));
        GradientDrawable background = new GradientDrawable();
        background.setColor(Color.parseColor("#EE262430"));
        background.setCornerRadius(dp(activity, 18));
        card.setBackground(background);
        card.setElevation(dp(activity, 8));
        TextView text = new TextView(activity);
        text.setText("正在播放《" + TITLE + "》");
        text.setTextColor(Color.WHITE);
        text.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        text.setTypeface(Typeface.DEFAULT_BOLD);
        card.addView(text, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        Button mute = new Button(activity);
        mute.setText("不听");
        mute.setAllCaps(false);
        mute.setTextColor(Color.parseColor("#262430"));
        mute.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        mute.setTypeface(Typeface.DEFAULT_BOLD);
        mute.setMinWidth(0);
        mute.setMinimumWidth(0);
        mute.setMinHeight(0);
        mute.setMinimumHeight(0);
        GradientDrawable button = new GradientDrawable();
        button.setColor(Color.WHITE);
        button.setCornerRadius(dp(activity, 14));
        mute.setBackground(button);
        mute.setPadding(dp(activity, 16), dp(activity, 6), dp(activity, 16), dp(activity, 6));
        mute.setOnClickListener(v -> stop());
        card.addView(mute, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        ViewGroup root = activity.findViewById(android.R.id.content);
        if (root == null) return;
        FrameLayout.LayoutParams params = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        params.gravity = Gravity.BOTTOM;
        params.setMargins(dp(activity, 16), 0, dp(activity, 16), dp(activity, 92));
        root.addView(card, params);
        banner = card;
    }

    private static void removeBanner() {
        View view = banner;
        banner = null;
        if (view != null && view.getParent() instanceof ViewGroup) {
            ((ViewGroup) view.getParent()).removeView(view);
        }
    }

    private static int dp(Context c, int value) {
        return Math.round(c.getResources().getDisplayMetrics().density * value);
    }
}
