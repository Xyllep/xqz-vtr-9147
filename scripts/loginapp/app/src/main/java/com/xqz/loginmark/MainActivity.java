package com.xqz.loginmark;

import android.app.Activity;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.os.Bundle;
import android.view.Gravity;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

/**
 * Проверка персистентности: при каждом запуске PREV = прошлое CUR, CUR = новое время.
 * Если после перезагрузки AVD PREV == старый CUR — данные пережили рестарт.
 */
public class MainActivity extends Activity {
    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        SharedPreferences p = getSharedPreferences("mark", MODE_PRIVATE);
        String cur = p.getString("cur", "none");
        String prev = p.getString("prev", "none");
        String now = String.valueOf(System.currentTimeMillis());
        p.edit().putString("prev", cur).putString("cur", now).apply();

        LinearLayout l = new LinearLayout(this);
        l.setOrientation(LinearLayout.VERTICAL);
        l.setGravity(Gravity.CENTER);
        l.setBackgroundColor(Color.parseColor("#0d0b14"));

        TextView t = new TextView(this);
        t.setId(101);
        t.setText("CUR=" + now + "\nPREV=" + prev + "\nWAS=" + cur);
        t.setTextColor(Color.WHITE);
        t.setTextSize(22);
        t.setGravity(Gravity.CENTER);
        l.addView(t);

        Button btn = new Button(this);
        btn.setId(102);
        btn.setText("RESET (новая сессия)");
        btn.setOnClickListener(v -> {
            p.edit().putString("prev", "none").putString("cur", String.valueOf(System.currentTimeMillis())).apply();
            recreate();
        });
        l.addView(btn);

        setContentView(l);
    }
}
