package com.todaytodo.app;

import android.app.*;
import android.content.*;
import android.media.*;
import android.net.Uri;
import android.provider.OpenableColumns;
import android.webkit.WebView;
import android.widget.Toast;
import android.util.Log;
import java.io.*;
import java.net.*;
import java.security.MessageDigest;
import java.util.concurrent.*;
import org.json.*;

public final class RingHub {
    private static final int PICK=23467, LIMIT=5242880;
    private static final String ROOT="https://raw.githubusercontent.com/peopleonethree/Ji-Yi-Xia-Ringtones/main/";
    private static final String REPO="https://github.com/peopleonethree/Ji-Yi-Xia-Ringtones";
    private static final ExecutorService IO=Executors.newSingleThreadExecutor();
    private static SharedPreferences store(Context c){return c.getSharedPreferences("ring_library",0);}
    private static File audio(Context c,String id){return new File(c.getFilesDir(),"custom-rings/"+id+".audio");}
    public static void early(NotificationManager manager){
        String id="lab_early_quiet";
        if(manager.getNotificationChannel(id)!=null)return;
        NotificationChannel old=manager.getNotificationChannel("todo_reminder");
        int level=old==null?4:old.getImportance();
        NotificationChannel next=new NotificationChannel(id,"提前提醒（无铃声）",level);
        next.setSound(null,null);
        next.setVibrationPattern(new long[]{0,120,90,120});
        next.enableVibration(old==null || old.shouldVibrate());
        manager.createNotificationChannel(next);
    }
    public static void init(Context c){
        if(!"com.todaytodo.lab".equals(c.getPackageName()))return;
        SharedPreferences prefs=c.getSharedPreferences("today_todo_settings",0);
        String old=prefs.getString("ring_uri","");
        if(old.startsWith("file:") && new File(Uri.parse(old).getPath()).isFile())return;
        if(!old.isEmpty() && !old.startsWith("content://media/") && !old.startsWith("content://settings/") && !old.startsWith("android.resource:") && !old.startsWith("file:"))return;
        JSONArray rows=new JSONArray();
        LabRings.append(c,rows);
        JSONObject first=null;
        for(int i=0;i<rows.length();i++)if("记一下 · 清脆".equals(rows.optJSONObject(i).optString("type"))){first=rows.optJSONObject(i);break;}
        if(first!=null && "晴窗".equals(first.optString("name")))
            prefs.edit().putString("ring_uri",first.optString("uri")).putString("ring_name","晴窗").apply();
    }
    public static void mine(Context c,JSONArray rows) throws Exception {
        String active=c.getSharedPreferences("today_todo_settings",0).getString("ring_uri","");
        boolean found=false;
        for(String id:store(c).getAll().keySet()){
            File f=audio(c,id);
            if(!f.isFile())continue;
            String url=Uri.fromFile(f).toString();
            rows.put(new JSONObject().put("name",store(c).getString(id,"自选")).put("uri",url).put("type","我的铃声"));
            if(url.equals(active))found=true;
        }
        if(!found && active.startsWith("content://") && !active.startsWith("content://media/") && !active.startsWith("content://settings/"))
            rows.put(new JSONObject().put("name",c.getSharedPreferences("today_todo_settings",0).getString("ring_name","自选")).put("uri",active).put("type","我的铃声"));
    }
    private static void note(Activity a,String message){
        a.runOnUiThread(()->{if(!a.isDestroyed())Toast.makeText(a,message,Toast.LENGTH_SHORT).show();});
    }
    private static InputStream fetch(String path)throws Exception{
        HttpURLConnection h=(HttpURLConnection)new URL(ROOT+path).openConnection();
        h.setInstanceFollowRedirects(false);h.setConnectTimeout(9000);h.setReadTimeout(12000);
        if(h.getResponseCode()!=200)throw new IOException("HTTP "+h.getResponseCode());
        return h.getInputStream();
    }
    private static void save(Activity a,WebView web,InputStream source,String name,String hash)throws Exception{
        File temp=null;
        try(InputStream in=source){
            temp=File.createTempFile("clip",".tmp",a.getCacheDir());
            MessageDigest sha=MessageDigest.getInstance("SHA-256");
            try(OutputStream out=new FileOutputStream(temp)){
                int n,total=0;byte[] buf=new byte[16384];
                while((n=in.read(buf))!=-1){
                    if((total+=n)>LIMIT)throw new IOException("size");
                    sha.update(buf,0,n);out.write(buf,0,n);
                }
            }
            String id=String.format("%064x",new java.math.BigInteger(1,sha.digest()));
            if(hash!=null && !id.equals(hash))throw new IOException("checksum");
            MediaPlayer mp=new MediaPlayer();
            try{
                mp.setDataSource(temp.getAbsolutePath());mp.prepare();
                if(mp.getDuration()<100 || mp.getDuration()>10000 || mp.getVideoWidth()>0)throw new IOException("length");
            } finally {mp.release();}
            File f=audio(a,id);
            if(!f.isFile()){
                f.getParentFile().mkdirs();
                if(!temp.renameTo(f))throw new IOException("save");
                store(a).edit().putString(id,name).apply();
            }
            a.runOnUiThread(()->{if(!a.isDestroyed() && web!=null)web.evaluateJavascript("window.refreshRingLibrary && window.refreshRingLibrary()",null);});
            note(a,"已加入我的铃声，当前选择不变");
        } finally {if(temp!=null && temp.exists())temp.delete();}
    }
    private static void error(Activity a,Exception e){
        Log.w("RingHub","Audio unavailable: "+e.getClass().getSimpleName());
        note(a,"未能添加，请检查网络或音频格式（10 秒、5 MB 以内）");
    }
    public static boolean result(Activity a,int code,int status,Intent data,WebView web){
        if(code!=PICK)return false;
        if(status!=Activity.RESULT_OK || data==null || data.getData()==null)return true;
        Uri uri=data.getData();
        if(!"content".equals(uri.getScheme()))return true;
        IO.execute(()->{
            try{
                String name="自选铃声";
                try(android.database.Cursor cursor=a.getContentResolver().query(uri,new String[]{OpenableColumns.DISPLAY_NAME},null,null,null)){
                    if(cursor!=null && cursor.moveToFirst() && cursor.getString(0)!=null)name=cursor.getString(0);
                }
                save(a,web,a.getContentResolver().openInputStream(uri),name,null);
            }catch(Exception ex){error(a,ex);}
        });
        return true;
    }
    public static void action(Activity a,WebView web,String mode){
        if(!"com.todaytodo.lab".equals(a.getPackageName()))return;
        a.runOnUiThread(()->{
            try{
                if("import".equals(mode)){
                    a.startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("audio/*"),PICK);
                }else if("upload".equals(mode)){
                    new AlertDialog.Builder(a).setTitle("公开投稿到 GitHub")
                        .setMessage("登录 GitHub，附上音频 ZIP 或分享链接，写明作者、来源与许可。提交后公开，审核通过后进入下载列表。不会自动上传本机文件。")
                        .setNegativeButton("取消",null).setPositiveButton("打开投稿页",(d,w)->{
                            try{a.startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(REPO+"/issues/new?title="+Uri.encode("铃声投稿"))));}
                            catch(Exception e){note(a,"请先安装浏览器");}
                        }).show();
                }else if("download".equals(mode)){
                    note(a,"正在获取 GitHub 铃声库…");
                    IO.execute(()->{
                        try(InputStream in=fetch("catalog.json")){
                            ByteArrayOutputStream out=new ByteArrayOutputStream();
                            byte[] buf=new byte[4096];int n;
                            while((n=in.read(buf))!=-1){if(out.size()+n>262144)throw new IOException("catalog");out.write(buf,0,n);}
                            JSONArray arr=new JSONArray(out.toString("UTF-8"));
                            String[] names=new String[arr.length()];
                            for(int i=0;i<names.length;i++)names[i]=arr.getJSONObject(i).getString("name");
                            a.runOnUiThread(()->{
                                if(a.isDestroyed()||a.isFinishing())return;
                                new AlertDialog.Builder(a).setTitle("选择下载 · GitHub").setItems(names,(d,i)->IO.execute(()->{
                                    try{
                                        JSONObject row=arr.getJSONObject(i);
                                        String file=row.getString("file"),sha=row.getString("sha256");
                                        if(!file.matches("[a-zA-Z0-9_-]+[.](wav|mp3|m4a|ogg)") || !sha.matches("[0-9a-f]{64}"))throw new IOException("catalog");
                                        save(a,web,fetch(file),names[i],sha);
                                    }catch(Exception e){error(a,e);}
                                })).setNegativeButton("取消",null).show();
                            });
                        }catch(Exception e){note(a,"GitHub 暂时不可用，已下载的铃声仍可使用");Log.w("RingHub","Catalog "+e.getClass().getSimpleName());}
                    });
                }
            }catch(Exception ex){note(a,"无法打开，请检查文件管理器");}
        });
    }
}
