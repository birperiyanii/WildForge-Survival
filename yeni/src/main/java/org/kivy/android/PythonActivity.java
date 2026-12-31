package org.kivy.android;
import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
/** Deneme: oyunun yerine geçen boş etkinlik; "simge" bilgisiyle gerçek WilderaActivity kodunu çağırır. */
public class PythonActivity extends Activity {
    @Override protected void onCreate(Bundle b) { super.onCreate(b); android.util.Log.i("simge", "acildi " + getClass().getName() + " " + getComponentName().getClassName()); is(getIntent()); }
    @Override protected void onNewIntent(Intent i) { super.onNewIntent(i); is(i); }
    void is(Intent i) {
        String k = i.getStringExtra("simge");
        try {
            Class<?> c = Class.forName("org.wildera.WilderaActivity");
            if (k != null) android.util.Log.i("simge", "degis " + k + " " + c.getMethod("simgeYap", Context.class, String.class).invoke(null, this, k));
            android.util.Log.i("simge", "simdi " + c.getMethod("simge", Context.class).invoke(null, this));
        } catch (Exception e) { android.util.Log.i("simge", "yok " + e); }
    }
}
