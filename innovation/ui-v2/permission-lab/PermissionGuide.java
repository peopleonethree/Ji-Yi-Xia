package com.todaytodo.app;

import android.app.*;
import android.content.*;
import android.content.pm.PackageManager;
import android.graphics.Typeface;
import android.net.Uri;
import android.os.*;
import android.provider.Settings;
import android.view.View;
import android.widget.*;
import java.lang.ref.WeakReference;
import static android.Manifest.permission.*;

public final class PermissionGuide {
    private static final String NOTIFY="android.permission.POST_NOTIFICATIONS";
    private static final String DUE="todo_due_app_playback";
    private static final String PREF="permission_guide";
    private static final int REQUEST=24551;
    private static WeakReference<LinearLayout> panel=new WeakReference<>(null);
    private static WeakReference<AlertDialog> prompt=new WeakReference<>(null);
    private static SharedPreferences prefs(Activity a){return a.getSharedPreferences(PREF,0);}
    private static boolean live(Activity a){return !a.isFinishing()&&!a.isDestroyed()&&"com.todaytodo.lab".equals(a.getPackageName());}
    private static boolean busy(){
        AlertDialog d=prompt.get();return d!=null&&d.isShowing();
    }
    private static boolean granted(Activity a,String p){return a.checkSelfPermission(p)==PackageManager.PERMISSION_GRANTED;}
    private static boolean exact(Activity a){
        return Build.VERSION.SDK_INT<31 || a.getSystemService(AlarmManager.class).canScheduleExactAlarms();
    }
    private static int blocked(Activity a){
        NotificationManager n=a.getSystemService(NotificationManager.class);
        if(!n.areNotificationsEnabled() || (Build.VERSION.SDK_INT>=33&&!granted(a,NOTIFY)))return 1;
        NotificationChannel c=n.getNotificationChannel(DUE);
        if(c!=null&&c.getImportance()==NotificationManager.IMPORTANCE_NONE)return 2;
        return exact(a)?0:3;
    }
    private static void say(Activity a,String text){Toast.makeText(a,text,Toast.LENGTH_LONG).show();}
    private static Uri own(Activity a){return Uri.fromParts("package",a.getPackageName(),null);}
    private static void open(Activity a,Intent intent){
        try{a.startActivity(intent);}
        catch(RuntimeException failure){
            try{a.startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,own(a)));}
            catch(RuntimeException ignored){say(a,"请在手机设置中找到记一下 · 功能测试");}
        }
    }
    private static void details(Activity a){open(a,new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,own(a)));}
    private static void notifications(Activity a){
        Intent i=new Intent(blocked(a)==2?Settings.ACTION_CHANNEL_NOTIFICATION_SETTINGS:Settings.ACTION_APP_NOTIFICATION_SETTINGS);
        i.putExtra(Settings.EXTRA_APP_PACKAGE,a.getPackageName()).putExtra(Settings.EXTRA_CHANNEL_ID,DUE);
        open(a,i);
    }
    private static void request(Activity a,String p){
        if(NOTIFY.equals(p)&&(Build.VERSION.SDK_INT<33||granted(a,p))){notifications(a);return;}
        if(granted(a,p)){details(a);return;}
        if(prefs(a).getBoolean(p,false)&&!a.shouldShowRequestPermissionRationale(p)){
            if(NOTIFY.equals(p))notifications(a);else details(a);
            return;
        }
        try{
            prefs(a).edit().putBoolean(p,true).apply();
            a.requestPermissions(new String[]{p},NOTIFY.equals(p)?1001:REQUEST);
        }catch(RuntimeException e){details(a);}
    }
    private static void show(Activity a,String title,String text,String yes,Runnable action){
        if(!live(a)||busy())return;
        AlertDialog d=new AlertDialog.Builder(a).setTitle(title).setMessage(text)
            .setPositiveButton(yes,(dialog,which)->action.run()).setNegativeButton("暂不开启",null).create();
        prompt=new WeakReference<>(d);
        d.show();
    }
    public static void first(Activity a){
        if(!live(a)||prefs(a).getBoolean("intro",false)||busy())return;
        AlertDialog d=new AlertDialog.Builder(a).setTitle("先记下，权限慢慢选")
            .setMessage("只写待办和笔记，可以直接开始。\n\n想准时收到提醒？检查通知、闹钟和后台设置。\n\n说话时用麦克风，拍照和扫描时用相机，导入手机联系人时才读取通讯录。\n\n以后可在「设置 → 权限管理」随时调整。")
            .setPositiveButton("查看权限",(x,y)->center(a)).setNegativeButton("直接开始",null).create();
        prompt=new WeakReference<>(d);
        d.show();
        prefs(a).edit().putBoolean("intro",true).apply();
    }
    public static boolean action(Activity a,String type){
        if(!live(a)||type==null)return false;
        String p="mic".equals(type)?RECORD_AUDIO:"camera".equals(type)?CAMERA:null;
        if(p!=null&&granted(a,p))return true;
        a.runOnUiThread(()->{
            if(!live(a)||busy())return;
            if(p!=null){
                boolean mic=RECORD_AUDIO.equals(p);
                show(a,mic?"使用麦克风":"使用相机",mic?
                    "语音输入、录音转写和语音附件需要录音。授权后请再点一次录音，暂不开启仍可打字。":
                    "拍照或扫描文件时需要相机。授权后请再点一次拍照或扫描，也可以从相册选择。",
                    "继续",()->request(a,p));
            }else if("center".equals(type))center(a);
            else if("notify".equals(type))request(a,NOTIFY);
            else if("reminder".equals(type)){
                int reason=blocked(a);
                if(reason==0){prefs(a).edit().remove("last").apply();return;}
                if(prefs(a).getInt("last",0)==reason)return;
                prefs(a).edit().putInt("last",reason).apply();
                String text=reason==1?"通知未开启，退出应用后可能收不到提醒。":reason==2?
                    "系统关闭了「到点提醒」通知通道，锁屏时可能不会响铃。":"未允许精确闹钟，提醒可能延迟。";
                show(a,"待办已保存",text+" 可稍后到设置 → 权限管理调整。","去检查",()->{
                    if(reason==3)alarm(a);else request(a,NOTIFY);
                });
            }
        });
        return false;
    }
    private static void alarm(Activity a){
        if(exact(a)){say(a,"当前可以安排精确提醒");return;}
        open(a,new Intent(Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM,own(a)));
    }
    public static void result(Activity a,int code,int[] values){
        if(code!=REQUEST && code!=1001)return;
        if(code==REQUEST)say(a,values.length>0&&values[0]==0?"已授权，请再点一次要使用的功能":"未开启，可稍后在权限管理中调整");
        refresh(a);
    }
    public static void refresh(Activity a){
        LinearLayout l=panel.get();
        if(l!=null&&l.getContext()==a&&l.isAttachedToWindow())fill(a,l);
        if(live(a)&&prefs(a).contains("last")&&blocked(a)==0)prefs(a).edit().remove("last").apply();
    }
    private static int dp(Activity a,int x){return Math.round(a.getResources().getDisplayMetrics().density*x);}
    private static void row(Activity a,LinearLayout box,String title,String text,Runnable action){
        TextView t=action==null?new TextView(a):new Button(a);
        t.setText(title+(text.isEmpty()?"":"\n"+text));
        t.setGravity(android.view.Gravity.START|android.view.Gravity.CENTER_VERTICAL);
        t.setAllCaps(false);t.setTextSize(action==null?15:14);
        t.setPadding(dp(a,12),dp(a,10),dp(a,12),dp(a,10));
        if(action==null&&text.isEmpty())t.setTypeface(Typeface.DEFAULT_BOLD);
        if(action!=null){t.setMinHeight(dp(a,52));t.setOnClickListener(v->action.run());}
        box.addView(t,-1,-2);
    }
    private static void permission(Activity a,LinearLayout l,String title,String p,String desc){
        boolean ok=granted(a,p);
        row(a,l,title+(ok?" · 已允许":" · 未开启"),desc,()->request(a,p));
    }
    private static void fill(Activity a,LinearLayout l){
        l.removeAllViews();
        int b=blocked(a);
        row(a,l,"准时提醒","",null);
        row(a,l,b==1?"通知 · 未开启":b==2?"到点提醒 · 通道关闭":"通知 · 已允许","到点、提前通知和后台提醒",()->request(a,NOTIFY));
        boolean ready=exact(a);
        row(a,l,"精确闹钟"+(ready?" · 可用":" · 未开启"),"按设定时间唤醒提醒",ready?null:()->alarm(a));
        boolean exempt=a.getSystemService(PowerManager.class).isIgnoringBatteryOptimizations(a.getPackageName());
        row(a,l,exempt?"电池优化 · 已豁免":"后台运行 · 可选","若锁屏提醒延迟，再检查电池限制",()->open(a,new Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS)));
        row(a,l,"自启动 · 按机型设置","重启后提醒异常时，到应用设置检查自启动",()->details(a));
        row(a,l,"使用时再开启","",null);
        permission(a,l,"麦克风",RECORD_AUDIO,"语音输入、转写、录音附件与语音消息");
        permission(a,l,"相机",CAMERA,"拍照和文件扫描，相册可单独选图");
        permission(a,l,"通讯录",READ_CONTACTS,"导入姓名和号码，核对后再保存");
        row(a,l,"应用更新","仅安装已校验的更新包时需要允许此来源安装。当前"+(a.getPackageManager().canRequestPackageInstalls()?"已允许。":"未允许。"),null);
        row(a,l,"由系统处理","设备验证使用指纹、面容或锁屏密码。文件和铃声由你单独选取。拨号由系统电话应用确认。",null);
        row(a,l,"无需手动授权","联网用于云端识别、AI、同步和下载。振动、开机恢复提醒、短时唤醒与前台媒体播放用于后台响铃。",null);
    }
    private static void center(Activity a){
        if(!live(a))return;
        ScrollView scroll=new ScrollView(a);
        LinearLayout l=new LinearLayout(a);l.setOrientation(LinearLayout.VERTICAL);
        l.setPadding(dp(a,12),0,dp(a,12),0);
        scroll.addView(l);panel=new WeakReference<>(l);fill(a,l);
        AlertDialog d=new AlertDialog.Builder(a).setTitle("权限管理").setView(scroll).setPositiveButton("完成",null).create();
        prompt=new WeakReference<>(d);
        d.show();
    }
}
