package org.wildera;

import android.content.ComponentName;
import android.content.Context;
import android.content.pm.ActivityInfo;
import android.content.pm.PackageManager;
import android.os.Build;
import java.util.ArrayList;
import java.util.List;

/**
 * 1.0.0.4.4: oyunun asıl etkinliği. Uygulama simgeleri bunun takma adlarıdır (activity-alias); her an tam biri açıktır.
 * Varsayılan simgenin takma adı eski sürümlerin etkinlik adını taşır (org.kivy.android.PythonActivity): güncellemede ana
 * ekrandaki kısayol yerinde kalır. Bir simge anahtarı yayımlandıktan sonra adı değişmez ve listeden çıkmaz.
 */
public class WilderaActivity extends org.kivy.android.PythonActivity {
    static final String ILK = "org.kivy.android.PythonActivity";
    static final String ON = "org.wildera.Simge_";
    public static final String VARSAYILAN = "harf";

    static List<String> adlar(Context c) {
        List<String> o = new ArrayList<>();
        try {
            ActivityInfo[] l = c.getPackageManager().getPackageInfo(c.getPackageName(),
                    PackageManager.GET_ACTIVITIES | PackageManager.MATCH_DISABLED_COMPONENTS).activities;
            for (ActivityInfo a : l) {
                if (a.targetActivity != null && (a.name.equals(ILK) || a.name.startsWith(ON))) {
                    o.add(a.name);
                }
            }
        } catch (Exception e) {
            android.util.Log.w("wildera", "simge listesi", e);
        }
        return o;
    }

    static boolean acik(Context c, String ad) {
        int s = c.getPackageManager().getComponentEnabledSetting(new ComponentName(c.getPackageName(), ad));
        return s == PackageManager.COMPONENT_ENABLED_STATE_ENABLED
                || (s == PackageManager.COMPONENT_ENABLED_STATE_DEFAULT && ad.equals(ILK));
    }

    static String anahtar(String ad) {
        return ad.equals(ILK) ? VARSAYILAN : ad.substring(ON.length());
    }

    /** Açık simgenin anahtarı; tam bir simge açık değilse boş. */
    public static String simge(Context c) {
        String o = "";
        for (String a : adlar(c)) {
            if (acik(c, a)) {
                if (!o.isEmpty()) {
                    return "";
                }
                o = anahtar(a);
            }
        }
        return o;
    }

    /** Simgeyi değiştirir. Önce yenisi açılır, sonra öbürleri kapanır: uygulama hiçbir an simgesiz kalmaz. */
    public static boolean simgeYap(Context c, String k) {
        List<String> l = adlar(c);
        String yeni = k.equals(VARSAYILAN) ? ILK : ON + k;
        if (!l.contains(yeni)) {
            return false;
        }
        if (k.equals(simge(c))) {
            return true;
        }
        PackageManager p = c.getPackageManager();
        int kal = PackageManager.DONT_KILL_APP;
        if (Build.VERSION.SDK_INT >= 33) {
            List<PackageManager.ComponentEnabledSetting> s = new ArrayList<>();
            for (String a : l) {
                s.add(new PackageManager.ComponentEnabledSetting(new ComponentName(c.getPackageName(), a), hal(a, yeni), kal));
            }
            p.setComponentEnabledSettings(s);
        } else {
            p.setComponentEnabledSetting(new ComponentName(c.getPackageName(), yeni), hal(yeni, yeni), kal);
            for (String a : l) {
                if (!a.equals(yeni)) {
                    p.setComponentEnabledSetting(new ComponentName(c.getPackageName(), a), hal(a, yeni), kal);
                }
            }
        }
        return k.equals(simge(c));
    }

    private static int hal(String a, String yeni) {
        return a.equals(yeni) ? PackageManager.COMPONENT_ENABLED_STATE_ENABLED : PackageManager.COMPONENT_ENABLED_STATE_DISABLED;
    }

    /** Hiçbiri ya da birden çoğu açıksa varsayılana döner. */
    static void onar(Context c) {
        if (simge(c).isEmpty()) {
            for (String a : adlar(c)) {
                if (acik(c, a) && !a.equals(ILK)) {
                    simgeYap(c, anahtar(a));
                    return;
                }
            }
            simgeYap(c, VARSAYILAN);
        }
    }
}
