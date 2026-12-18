package com.todaytodo.app;
import android.content.Context;
import android.net.Uri;
import android.util.Log;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.*;

public final class LabRings {
    public static synchronized void append(Context c, JSONArray rows) {
        if (!"com.todaytodo.lab".equals(c.getPackageName())) return;
        try { RingHub.mine(c,rows); } catch(Exception ex){Log.w("LabRings","custom list unavailable");}
        add(c,rows,"guizhou-v9","记一下 · 原创",new String[]{"归舟未至·第九版"});
        add(c,rows,"rings20","记一下 · 清脆",new String[]{"晴窗","轻敲","露珠","星铃"});
        add(c,rows,"seasons-v5","听见四季",new String[]{"晨鸠轻唤","杜鹃四声","布谷报春","夜莺小调","冬林鸟语","草间弹弦","篱下秋声","盛夏蝉歌","蟪蛄晚唱","雨后蛙鼓","叶上雨珠","秋叶随风","树影沙沙","浪花拍岸","檐下听雨","风过麦浪","松涛入谷","清溪绕石","林间细雨","流水轻吟"});
    }
    public static boolean loop(Uri uri) {
        String path=uri.getPath();
        if ("file".equals(uri.getScheme()) && path!=null &&
                (path.contains("/files/guizhou-v9/") || path.contains("/files/seasons-v5/") || path.contains("/files/rings20/") || path.contains("/files/custom-rings/"))) {
            Log.i("LabRings","prepare "+path.substring(path.indexOf("/files/")+7));
            return false;
        }
        return true;
    }
    private static void add(Context c, JSONArray rows, String group, String title, String[] names) {
        for (int i=0;i<names.length;i++) {
            String asset = group + "/" + (i+1) + ".wav";
            File file = new File(c.getFilesDir(),asset);
            try {
                if (!file.isFile() || file.length()==0) {
                    File dir=file.getParentFile();
                    if (!dir.isDirectory() && !dir.mkdirs()) throw new IOException("ring directory");
                    File temp=new File(dir,file.getName()+".tmp");
                    try (InputStream in=c.getAssets().open(asset);
                         OutputStream out=new FileOutputStream(temp)) {
                        byte[] bytes=new byte[8192];
                        int n;
                        while ((n=in.read(bytes))!=-1) out.write(bytes,0,n);
                    }
                    if (!temp.renameTo(file)) throw new IOException("ring install");
                }
                rows.put(new JSONObject().put("name",names[i]).put("type",title)
                    .put("uri",Uri.fromFile(file).toString()));
            } catch (Exception ex) { Log.e("LabRings",asset,ex); }
        }
    }
}
