
package com.enz1go.skyblock;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.Typeface;
import android.os.Bundle;
import android.text.InputType;
import android.view.Gravity;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public final class MainActivity extends Activity {
    private static final String DEFAULT_SERVER = "http://192.168.1.100:8080";
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private EditText serverInput;
    private TextView statusView;
    private TextView worldView;
    private Button connectButton;
    private Button worldButton;
    private Button threeDButton;

    @Override
    public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setStatusBarColor(Color.rgb(15, 23, 42));
        getWindow().setNavigationBarColor(Color.rgb(15, 23, 42));
        buildUi();
    }

    private int dp(float value) {
        return (int) (value * getResources().getDisplayMetrics().density + 0.5f);
    }

    private TextView text(String value, int size, int color) {
        TextView view = new TextView(this);
        view.setText(value);
        view.setTextSize(size);
        view.setTextColor(color);
        return view;
    }

    private void buildUi() {
        ScrollView scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(20), dp(28), dp(20), dp(24));
        root.setBackgroundColor(Color.rgb(10, 15, 26));
        scroll.addView(root);

        TextView title = text("Enz1GO", 30, Color.WHITE);
        title.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        root.addView(title);

        TextView subtitle = text("SKY BLOCK  •  ANDROID TEST CLIENT  0.3.1", 12, Color.rgb(125, 211, 252));
        subtitle.setPadding(0, dp(4), 0, dp(22));
        root.addView(subtitle);

        root.addView(text("Адрес локального сервера", 14, Color.rgb(203, 213, 225)));

        serverInput = new EditText(this);
        serverInput.setSingleLine(true);
        serverInput.setTextSize(15);
        serverInput.setTextColor(Color.WHITE);
        serverInput.setHintTextColor(Color.rgb(148, 163, 184));
        serverInput.setHint("http://IP_КОМПЬЮТЕРА:8080");
        serverInput.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI);
        serverInput.setPadding(dp(14), dp(12), dp(14), dp(12));
        serverInput.setBackgroundColor(Color.rgb(30, 41, 59));
        serverInput.setText(getPreferences(MODE_PRIVATE).getString("server", DEFAULT_SERVER));
        LinearLayout.LayoutParams inputParams = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        inputParams.topMargin = dp(8);
        root.addView(serverInput, inputParams);

        connectButton = button("Проверить подключение");
        worldButton = button("Загрузить данные Sky Block");
        threeDButton = button("Открыть Sky Block в 3D");
        LinearLayout.LayoutParams buttonParams = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, dp(52));
        buttonParams.topMargin = dp(14);
        root.addView(connectButton, buttonParams);
        LinearLayout.LayoutParams worldParams = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, dp(52));
        worldParams.topMargin = dp(10);
        root.addView(worldButton, worldParams);
        LinearLayout.LayoutParams threeDParams = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT, dp(52));
        threeDParams.topMargin = dp(10);
        root.addView(threeDButton, threeDParams);

        TextView section = text("СОСТОЯНИЕ СВЯЗИ", 12, Color.rgb(125, 211, 252));
        section.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        section.setPadding(0, dp(26), 0, dp(8));
        root.addView(section);

        statusView = panel("Пока не подключено. Укажи IP компьютера и нажми «Проверить подключение».");
        root.addView(statusView);

        TextView worldSection = text("МИР G1048", 12, Color.rgb(125, 211, 252));
        worldSection.setTypeface(Typeface.DEFAULT, Typeface.BOLD);
        worldSection.setPadding(0, dp(22), 0, dp(8));
        root.addView(worldSection);

        worldView = panel("Данные мира ещё не запрошены.");
        root.addView(worldView);

        TextView notice = text(
                "Это ранний диагностический клиент Enz1GO. Он подключается к локальному HTTP API и получает данные мира и чанков. " +
                "3D-просмотр настоящей карты, локальное движение, разрушение и установка блоков с сохранением на сервере. Оригинальный протокол Blockman GO, инвентарь, рецепты, синхронизация игроков и игровой чат ещё не реализованы.",
                12, Color.rgb(148, 163, 184));
        notice.setPadding(0, dp(22), 0, dp(8));
        root.addView(notice);

        connectButton.setOnClickListener(v -> connect());
        worldButton.setOnClickListener(v -> loadWorld());
        threeDButton.setOnClickListener(v -> openWorld3D());
        setContentView(scroll);
    }

    private Button button(String label) {
        Button b = new Button(this);
        b.setText(label);
        b.setAllCaps(false);
        b.setTextSize(15);
        b.setTextColor(Color.WHITE);
        b.setBackgroundTintList(android.content.res.ColorStateList.valueOf(Color.rgb(37, 99, 235)));
        return b;
    }

    private TextView panel(String value) {
        TextView view = text(value, 14, Color.rgb(226, 232, 240));
        view.setPadding(dp(14), dp(14), dp(14), dp(14));
        view.setBackgroundColor(Color.rgb(30, 41, 59));
        view.setGravity(Gravity.START);
        return view;
    }

    private String baseUrl() {
        String value = serverInput.getText().toString().trim();
        while (value.endsWith("/")) value = value.substring(0, value.length() - 1);
        if (!value.startsWith("http://") && !value.startsWith("https://")) value = "http://" + value;
        if (value.isEmpty()) throw new IllegalArgumentException("Укажи адрес сервера");
        getPreferences(MODE_PRIVATE).edit().putString("server", value).apply();
        return value;
    }

    private JSONObject request(String urlText, String method, JSONObject body) throws Exception {
        HttpURLConnection connection = (HttpURLConnection) new URL(urlText).openConnection();
        connection.setRequestMethod(method);
        connection.setConnectTimeout(5000);
        connection.setReadTimeout(8000);
        connection.setRequestProperty("Accept", "application/json");
        if (body != null) {
            connection.setDoOutput(true);
            connection.setRequestProperty("Content-Type", "application/json; charset=utf-8");
            byte[] bytes = body.toString().getBytes(StandardCharsets.UTF_8);
            try (OutputStream out = connection.getOutputStream()) {
                out.write(bytes);
            }
        }
        int code = connection.getResponseCode();
        InputStream input = code >= 200 && code < 400
                ? connection.getInputStream() : connection.getErrorStream();
        ByteArrayOutputStream output = new ByteArrayOutputStream();
        if (input != null) {
            try (InputStream in = input) {
                byte[] buffer = new byte[8192];
                int read;
                while ((read = in.read(buffer)) != -1) output.write(buffer, 0, read);
            }
        }
        connection.disconnect();
        String response = output.toString(StandardCharsets.UTF_8.name());
        JSONObject json = response.isEmpty() ? new JSONObject() : new JSONObject(response);
        if (code < 200 || code >= 300) {
            throw new IllegalStateException("HTTP " + code + ": " + json.optString("error", response));
        }
        return json;
    }

    private void openWorld3D() {
        try {
            Intent intent = new Intent(this, SkyWorldActivity.class);
            intent.putExtra("server_url", baseUrl());
            startActivity(intent);
        } catch (Exception e) {
            Toast.makeText(this, e.getMessage(), Toast.LENGTH_SHORT).show();
        }
    }

    private void connect() {
        final String base;
        try {
            base = baseUrl();
        } catch (Exception e) {
            Toast.makeText(this, e.getMessage(), Toast.LENGTH_SHORT).show();
            return;
        }
        setBusy(true);
        statusView.setText("Подключаюсь к " + base + " …");
        worker.execute(() -> {
            try {
                JSONObject status = request(base + "/api/v1/status", "GET", null);
                JSONObject hello = new JSONObject();
                hello.put("client_name", "Enz1GO Android 0.1.0");
                request(base + "/api/v1/client/hello", "POST", hello);
                JSONObject world = status.optJSONObject("world");
                JSONObject transport = status.optJSONObject("game_transport");
                String message = "Сервер отвечает.\n" +
                        "Версия: " + status.optString("version", "?") + "\n" +
                        "IP сервера: " + status.optString("lan_ip", "?") + "\n" +
                        "Мир: " + (world == null ? "?" : world.optString("game_id", "?")) + "\n" +
                        "Игровой протокол: " + (transport == null ? "unknown" : transport.optString("status", "unknown"));
                runOnUiThread(() -> statusView.setText(message));
            } catch (Exception e) {
                runOnUiThread(() -> statusView.setText("Не удалось подключиться:\n" + e.getMessage()));
            } finally {
                runOnUiThread(() -> setBusy(false));
            }
        });
    }

    private void loadWorld() {
        final String base;
        try {
            base = baseUrl();
        } catch (Exception e) {
            Toast.makeText(this, e.getMessage(), Toast.LENGTH_SHORT).show();
            return;
        }
        setBusy(true);
        worldView.setText("Читаю каталог регионов и стартовый чанк…");
        worker.execute(() -> {
            try {
                JSONObject infoResponse = request(base + "/api/v1/world/info", "GET", null);
                JSONObject world = infoResponse.getJSONObject("world");
                JSONObject spawn = world.optJSONObject("spawn");
                JSONObject spawnChunk = world.optJSONObject("spawn_chunk");
                if (spawn == null || spawnChunk == null) throw new IllegalStateException("В конфиге мира не найдена точка спавна");
                String chunkText = "Стартовые координаты: " +
                        spawn.optInt("x") + ", " + spawn.optInt("y") + ", " + spawn.optInt("z") +
                        "\nСтартовый чанк: " + spawnChunk.optInt("x") + ", " + spawnChunk.optInt("z");
                JSONObject chunk = request(base + "/api/v1/world/chunk?x=" +
                        spawnChunk.optInt("x") + "&z=" + spawnChunk.optInt("z"), "GET", null);
                JSONArray sections = chunk.optJSONArray("sections");
                JSONObject bounds = world.getJSONObject("chunk_bounds");
                String result = "Игра: Sky Block (g1048)\n" +
                        "Регионов: " + world.optInt("region_count") + "\n" +
                        "Чанков: " + world.optInt("chunk_count") + "\n" +
                        "Границы X: " + bounds.optInt("x_min") + " … " + bounds.optInt("x_max") + "\n" +
                        "Границы Z: " + bounds.optInt("z_min") + " … " + bounds.optInt("z_max") + "\n" +
                        chunkText + "\nСекций стартового чанка: " +
                        (sections == null ? 0 : sections.length()) + "\n" +
                        "Сущностей в чанке: " + chunk.optInt("entity_count") + "\nNBT / Anvil: OK";
                runOnUiThread(() -> worldView.setText(result));
            } catch (Exception e) {
                runOnUiThread(() -> worldView.setText("Не удалось загрузить данные мира:\n" + e.getMessage()));
            } finally {
                runOnUiThread(() -> setBusy(false));
            }
        });
    }

    private void setBusy(boolean busy) {
        connectButton.setEnabled(!busy);
        worldButton.setEnabled(!busy);
        threeDButton.setEnabled(!busy);
        connectButton.setText(busy ? "Запрос…" : "Проверить подключение");
    }

    @Override
    protected void onDestroy() {
        worker.shutdownNow();
        super.onDestroy();
    }
}