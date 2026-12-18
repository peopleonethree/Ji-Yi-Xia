package com.todaytodo.app;

import android.app.DownloadManager;
import android.app.Activity;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import java.io.File;
import java.util.Arrays;
import org.json.JSONArray;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.database.Cursor;
import android.net.Uri;
import android.os.Environment;
import android.os.ParcelFileDescriptor;
import android.provider.Settings;
import org.json.JSONException;
import org.json.JSONObject;
import java.io.InputStream;
import java.io.IOException;
import java.security.MessageDigest;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicBoolean;

public final class AppUpdates {
    private static final String RECORD = "release";
    private static final String DOWNLOAD_ID = "download";
    private static final String FILE = "file";
    private static final String VERIFIED = "verified";
    private static final ExecutorService WORK = Executors.newSingleThreadExecutor();
    private static final AtomicBoolean BUSY = new AtomicBoolean();
    private static volatile String view = "{}";
    private static volatile boolean tracking;
    private static volatile boolean waitingForPermission;
    private static boolean lab(Context c) { return "com.todaytodo.lab".equals(c.getPackageName()); }
    private AppUpdates() {}

    public static String run(Context context, String action) {
        if (!(context instanceof Activity)) return view;
        Activity activity=(Activity)context;
        boolean check="check".equals(action);
        if (!(check || ("status".equals(action) && (tracking || waitingForPermission))) || !BUSY.compareAndSet(false,true)) return view;
        if(check)show("checking","正在检查更新…",0,0);
        WORK.execute(()->{
            try {
                if(check)check(activity);
                else if(tracking)refresh(activity);
                else if(waitingForPermission && activity.getPackageManager().canRequestPackageInstalls()){
                    waitingForPermission=false;
                    refresh(activity);
                }
            } catch(Exception e){
                tracking=waitingForPermission=false;
                show("error",message(e),0,0);
            } finally { BUSY.set(false); }
        });
        return view;
    }

    public static String current(Context context) {
        try {
            return context.getPackageManager().getPackageInfo(context.getPackageName(), 0).versionName;
        } catch (Exception error) {
            return "";
        }
    }

    private static SharedPreferences prefs(Context c){
        return c.getSharedPreferences("app_updates",Context.MODE_PRIVATE);
    }

    private static DownloadManager downloads(Context c) throws IOException {
        DownloadManager manager=c.getSystemService(DownloadManager.class);
        if(manager==null)throw new IOException("系统下载服务不可用");
        return manager;
    }

    private static void check(Activity activity) throws Exception {
        tracking=waitingForPermission=false;
        SharedPreferences state=prefs(activity);
        String current=current(activity);
        boolean test=lab(activity);
        if(current.isEmpty())throw new JSONException("无法读取已安装版本");
        JSONObject response=fetch(test);
        String tag=response==null?"":response.getString("tag_name");
        if(response==null || !ReleaseInfo.newer(tag,current)){
            resetDownload(state);
            show("current",test?"当前已是最新测试版（"+current+"）":"已是最新正式版（"+current+"）",0,0);
            return;
        }
        ReleaseInfo release=ReleaseInfo.parse(response,test);
        long id=state.getLong(DOWNLOAD_ID,0);
        if(id!=0 && state.getString(FILE,"").startsWith("update-")){
            try {
                ReleaseInfo prior=readRelease(state,test);
                if(release.tag.equals(prior.tag) && release.size==prior.size && release.hash.equals(prior.hash)){
                    tracking=true;
                    refresh(activity);
                    if(tracking || state.contains(DOWNLOAD_ID))return;
                }
            }catch(JSONException badCache){resetDownload(state);}
        }
        resetDownload(state);
        String filename="update-"+System.currentTimeMillis()+"-"+release.name;
        DownloadManager.Request request=new DownloadManager.Request(Uri.parse(release.downloadUrl()))
                .setTitle(release.name).setMimeType("application/vnd.android.package-archive")
                .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE)
                .setDestinationInExternalFilesDir(activity,Environment.DIRECTORY_DOWNLOADS,filename);
        long download=downloads(activity).enqueue(request);
        state.edit().putString(RECORD,response.toString()).putString(FILE,filename).putLong(DOWNLOAD_ID,download).apply();
        tracking=true;
        show("downloading","正在下载 "+release.tag,0,release.size);
    }

    private static void refresh(Activity activity) throws Exception {
        SharedPreferences state=prefs(activity);
        DownloadManager manager=downloads(activity);
        long id=state.getLong(DOWNLOAD_ID,0);
        ReleaseInfo release=readRelease(state,lab(activity));
        if(id==0 || !ReleaseInfo.newer(release.tag,current(activity))){
            tracking=false;
            resetDownload(state);
            show("current","无需更新",0,0);
            return;
        }
        int status;
        int reason;
        long bytes;
        try (Cursor item = manager.query(new DownloadManager.Query().setFilterById(id))) {
            if (item == null || !item.moveToFirst()) {
                resetDownload(state);
                show("retry", "找不到已下载的文件，可以重新下载", 0, release.size);
                return;
            }
            status = item.getInt(item.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS));
            reason = item.getInt(item.getColumnIndexOrThrow(DownloadManager.COLUMN_REASON));
            bytes = item.getLong(item.getColumnIndexOrThrow(DownloadManager.COLUMN_BYTES_DOWNLOADED_SO_FAR));
        }
        if(status==DownloadManager.STATUS_FAILED){
            manager.remove(id);
            resetDownload(state);
            show("retry","下载失败（"+reason+"），请重新检查更新",0,release.size);
        }else if(status==DownloadManager.STATUS_SUCCESSFUL){
            tracking=false;
            show("verifying","正在核对大小、哈希、版本和签名…",bytes,release.size);
            Uri file=manager.getUriForDownloadedFile(id);
            try{
                if(file==null)throw new IOException("文件不存在");
                verify(manager,id,release);
                compatible(activity,state,release);
            }catch(Exception invalid){
                manager.remove(id);
                resetDownload(state);
                show("retry","安装包校验未通过或与本机版本不兼容，已停止安装",0,release.size);
                return;
            }
            if(!activity.getPackageManager().canRequestPackageInstalls()){
                waitingForPermission=true;
                launch(activity,new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                        Uri.fromParts("package",activity.getPackageName(),null)),true);
            }else{
                launch(activity,new Intent(Intent.ACTION_VIEW)
                        .setDataAndType(file,"application/vnd.android.package-archive")
                        .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION),false);
            }
        }else{
            tracking=true;
            show("downloading",status==DownloadManager.STATUS_PAUSED?"下载暂停，等待网络恢复":"正在下载 "+release.tag,bytes,release.size);
        }
    }

    @SuppressWarnings("deprecation")
    private static void compatible(Activity activity,SharedPreferences state,ReleaseInfo release)throws Exception{
        File dir=activity.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
        if(dir==null)throw new IOException("目录不可用");
        File apk=new File(dir,state.getString(FILE,""));
        if(!dir.getCanonicalFile().equals(apk.getCanonicalFile().getParentFile())||apk.length()!=release.size)
            throw new IOException("文件不匹配");
        PackageManager pm=activity.getPackageManager();
        PackageInfo old=pm.getPackageInfo(activity.getPackageName(),PackageManager.GET_SIGNATURES);
        PackageInfo next=pm.getPackageArchiveInfo(apk.getAbsolutePath(),PackageManager.GET_SIGNATURES);
        if(next==null || !old.packageName.equals(next.packageName)
                || !release.tag.equals("v"+next.versionName)
                || next.versionCode<=old.versionCode || old.signatures==null || old.signatures.length==0
                || !Arrays.equals(old.signatures,next.signatures))throw new IOException("安装包不兼容");
    }

    private static void launch(Activity activity,Intent intent,boolean permission){
        show("installing","正在打开系统安装流程…",0,0);
        activity.runOnUiThread(()->{
            if(activity.isFinishing() || activity.isDestroyed() || !activity.hasWindowFocus()){
                show("retry","已暂停安装，回到设置后请重新检查更新",0,0);
                return;
            }
            try{
                activity.startActivity(intent);
                show(permission?"permission":"sent",permission?"请允许此来源安装应用，返回后将继续安装。":"已交给系统安装。若已取消，可重新检查更新。",0,0);
            }catch(RuntimeException e){
                show("error","系统无法打开安装界面，请重新检查更新",0,0);
            }
        });
    }

    private static void resetDownload(SharedPreferences state) {
        tracking=false;
        state.edit().remove(RECORD).remove(DOWNLOAD_ID).remove(VERIFIED).remove(FILE).apply();
    }

    private static ReleaseInfo readRelease(SharedPreferences state,boolean test) throws JSONException {
        return ReleaseInfo.parse(new JSONObject(state.getString(RECORD, "{}")),test);
    }

    private static void verify(DownloadManager manager, long id, ReleaseInfo release) throws Exception {
        MessageDigest digest = MessageDigest.getInstance("SHA-256");
        long bytes = 0;
        try (InputStream stream = new ParcelFileDescriptor.AutoCloseInputStream(manager.openDownloadedFile(id))) {
            byte[] buffer = new byte[64 * 1024];
            for (int count; (count = stream.read(buffer)) != -1;) {
                bytes += count;
                digest.update(buffer, 0, count);
            }
        }
        StringBuilder hex = new StringBuilder(64);
        for (byte value : digest.digest()) hex.append(Character.forDigit((value & 255) >>> 4, 16))
                .append(Character.forDigit(value & 15, 16));
        if (bytes != release.size || !release.hash.equals(hex.toString())) {
            throw new IOException("下载内容与发布记录不一致");
        }
    }

    private static JSONObject fetch(boolean test) throws IOException, JSONException {
        try {
            String data = ReleaseInfo.read(test ? ReleaseInfo.LAB_API : ReleaseInfo.API, "application/vnd.github+json");
            return test ? ReleaseInfo.selectLab(new JSONArray(data)) : new JSONObject(data);
        } catch (IOException limited) {
            try {
                return ReleaseInfo.fallback(test);
            } catch (IOException | JSONException unavailable) {
                throw limited;
            }
        }
    }

    private static void show(String phase, String message, long bytes, long size) {
        try {
            view = new JSONObject().put("phase", phase).put("message", message)
                    .put("bytes", bytes).put("size", size).toString();
        } catch (JSONException error) {
            throw new IllegalStateException(error);
        }
    }

    private static String message(Exception error) {
        if (error instanceof JSONException || error.getMessage() != null && error.getMessage().startsWith("GitHub ")) {
            return "检查失败：" + error.getMessage();
        }
        return "操作失败，请检查网络或系统下载设置后重试";
    }
}

