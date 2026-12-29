
package com.enz1go.skyblock;

import android.app.Activity;
import android.opengl.GLES20;
import android.opengl.GLSurfaceView;
import android.opengl.Matrix;
import android.os.Bundle;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.FloatBuffer;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import android.util.Base64;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

import javax.microedition.khronos.egl.EGLConfig;
import javax.microedition.khronos.opengles.GL10;

public final class SkyWorldActivity extends Activity {
    private final ExecutorService loader = Executors.newSingleThreadExecutor();
    private WorldView worldView;
    private TextView hud;
    private String baseUrl;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        baseUrl = getIntent().getStringExtra("server_url");
        if (baseUrl == null || baseUrl.trim().isEmpty()) baseUrl = "http://192.168.1.100:8080";

        FrameLayout root = new FrameLayout(this);
        worldView = new WorldView(this);
        root.addView(worldView, new FrameLayout.LayoutParams(-1, -1));

        hud = new TextView(this);
        hud.setTextColor(0xffffffff);
        hud.setTextSize(13);
        hud.setPadding(14, 12, 14, 12);
        hud.setBackgroundColor(0x990c1728);
        hud.setText("SKY BLOCK · загружаю чанки с сервера…");
        FrameLayout.LayoutParams hp = new FrameLayout.LayoutParams(-2, -2, Gravity.TOP | Gravity.START);
        hp.setMargins(10, 10, 10, 0);
        root.addView(hud, hp);

        Button jump = new Button(this);
        jump.setText("ПРЫЖОК");
        jump.setAllCaps(false);
        jump.setTextSize(12);
        jump.setOnClickListener(v -> worldView.jump());
        FrameLayout.LayoutParams jp = new FrameLayout.LayoutParams(dp(112), dp(58), Gravity.BOTTOM | Gravity.RIGHT);
        jp.setMargins(0, 0, dp(18), dp(22));
        root.addView(jump, jp);

        Button mine = new Button(this);
        mine.setText("ЛОМАТЬ");
        mine.setAllCaps(false);
        mine.setTextSize(11);
        mine.setOnClickListener(v -> modifyBlock(false));
        FrameLayout.LayoutParams mp = new FrameLayout.LayoutParams(dp(112), dp(48), Gravity.BOTTOM | Gravity.RIGHT);
        mp.setMargins(0, 0, dp(18), dp(88));
        root.addView(mine, mp);

        Button place = new Button(this);
        place.setText("ПОСТАВИТЬ");
        place.setAllCaps(false);
        place.setTextSize(11);
        place.setOnClickListener(v -> modifyBlock(true));
        FrameLayout.LayoutParams pp = new FrameLayout.LayoutParams(dp(112), dp(48), Gravity.BOTTOM | Gravity.RIGHT);
        pp.setMargins(0, 0, dp(18), dp(142));
        root.addView(place, pp);

        Button back = new Button(this);
        back.setText("НАЗАД");
        back.setAllCaps(false);
        back.setTextSize(12);
        back.setOnClickListener(v -> finish());
        FrameLayout.LayoutParams bp = new FrameLayout.LayoutParams(dp(96), dp(48), Gravity.BOTTOM | Gravity.LEFT);
        bp.setMargins(dp(14), 0, 0, dp(20));
        root.addView(back, bp);

        TextView controls = new TextView(this);
        controls.setText("ЛЕВАЯ СТОРОНА — движение  ·  ПРАВАЯ — обзор");
        controls.setTextColor(0xffe6edf7);
        controls.setTextSize(11);
        controls.setPadding(10, 7, 10, 7);
        controls.setBackgroundColor(0x660c1728);
        FrameLayout.LayoutParams cp = new FrameLayout.LayoutParams(-2, -2, Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL);
        cp.bottomMargin = dp(28);
        root.addView(controls, cp);

        setContentView(root);
        loadWorld();
    }

    private int dp(float v) {
        return (int)(v * getResources().getDisplayMetrics().density + 0.5f);
    }

    private JSONObject getJson(String path) throws Exception {
        HttpURLConnection c = (HttpURLConnection)new URL(baseUrl + path).openConnection();
        c.setRequestMethod("GET");
        c.setConnectTimeout(7000);
        c.setReadTimeout(18000);
        c.setRequestProperty("Accept", "application/json");
        int code = c.getResponseCode();
        InputStream input = code >= 200 && code < 300 ? c.getInputStream() : c.getErrorStream();
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        if (input != null) {
            try (InputStream in = input) {
                byte[] buf = new byte[16384];
                int n;
                while ((n = in.read(buf)) >= 0) out.write(buf, 0, n);
            }
        }
        c.disconnect();
        String body = out.toString(StandardCharsets.UTF_8.name());
        if (code < 200 || code >= 300) throw new IllegalStateException("HTTP " + code + ": " + body);
        return new JSONObject(body);
    }

    private JSONObject postJson(String path, JSONObject payload) throws Exception {
        HttpURLConnection c = (HttpURLConnection)new URL(baseUrl + path).openConnection();
        c.setRequestMethod("POST");
        c.setDoOutput(true);
        c.setConnectTimeout(7000);
        c.setReadTimeout(18000);
        c.setRequestProperty("Content-Type", "application/json; charset=utf-8");
        try (OutputStream out = c.getOutputStream()) {
            out.write(payload.toString().getBytes(StandardCharsets.UTF_8));
        }
        int code = c.getResponseCode();
        InputStream input = code >= 200 && code < 300 ? c.getInputStream() : c.getErrorStream();
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        if (input != null) {
            try (InputStream in = input) {
                byte[] buf = new byte[8192];
                int n;
                while ((n = in.read(buf)) >= 0) out.write(buf, 0, n);
            }
        }
        c.disconnect();
        String body = out.toString(StandardCharsets.UTF_8.name());
        if (code < 200 || code >= 300) throw new IllegalStateException("HTTP " + code + ": " + body);
        return new JSONObject(body);
    }

    private void modifyBlock(boolean place) {
        BlockTarget target = worldView == null ? null : worldView.getTarget();
        if (target == null) {
            Toast.makeText(this, "Наведись на блок в пределах 5 метров", Toast.LENGTH_SHORT).show();
            return;
        }
        final int x = place ? target.placeX : target.x;
        final int y = place ? target.placeY : target.y;
        final int z = place ? target.placeZ : target.z;
        final int blockId = place ? 1 : 0;
        if (y < 0 || y > 255) {
            Toast.makeText(this, "За пределами высоты мира", Toast.LENGTH_SHORT).show();
            return;
        }
        loader.execute(() -> {
            try {
                JSONObject body = new JSONObject();
                body.put("x", x); body.put("y", y); body.put("z", z);
                body.put("block_id", blockId); body.put("meta", 0);
                postJson("/api/v1/world/block", body);
                worldView.setLocalBlock(x, y, z, blockId);
                runOnUiThread(() -> {
                    hud.setText((place ? "Блок установлен" : "Блок разрушен") +
                            " · " + x + ", " + y + ", " + z +
                            "\nИзменение сохранено на сервере");
                    Toast.makeText(this, place ? "Камень установлен" : "Блок разрушен", Toast.LENGTH_SHORT).show();
                });
            } catch (Exception e) {
                runOnUiThread(() -> Toast.makeText(this, "Ошибка блока: " + e.getMessage(), Toast.LENGTH_LONG).show());
            }
        });
    }

    private void loadWorld() {
        loader.execute(() -> {
            try {
                JSONObject info = getJson("/api/v1/world/info").getJSONObject("world");
                JSONObject spawn = info.getJSONObject("spawn");
                JSONObject spawnChunk = info.getJSONObject("spawn_chunk");
                int sx = spawnChunk.getInt("x");
                int sz = spawnChunk.getInt("z");
                int spawnY = (int)Math.floor(spawn.optDouble("y", 64));
                Map<Long, ChunkData> chunks = new HashMap<>();

                for (int dz = -1; dz <= 1; dz++) {
                    for (int dx = -1; dx <= 1; dx++) {
                        int cx = sx + dx;
                        int cz = sz + dz;
                        final String progress = "Sky Block · чанк " + cx + ", " + cz;
                        runOnUiThread(() -> hud.setText(progress));
                        try {
                            JSONObject response = getJson("/api/v1/world/chunk?x=" + cx + "&z=" + cz);
                            ChunkData chunk = ChunkData.fromJson(response);
                            chunks.put(key(cx, cz), chunk);
                        } catch (Exception missing) {
                            // At the outer edge, a neighbouring chunk may not exist.
                        }
                    }
                }
                if (!chunks.containsKey(key(sx, sz))) throw new IllegalStateException("Стартовый чанк отсутствует на сервере");
                runOnUiThread(() -> {
                    worldView.setWorld(chunks, (float)spawn.optDouble("x", sx * 16 + 8),
                            (float)spawn.optDouble("y", spawnY), (float)spawn.optDouble("z", sz * 16 + 8),
                            (float)spawn.optDouble("yaw", 0));
                    hud.setText("SKY BLOCK · " + chunks.size() + " чанков загружено\n" +
                            "Спавн: " + (int)spawn.optDouble("x") + ", " + spawnY + ", " + (int)spawn.optDouble("z") +
                            "\nДвижение: слева · обзор: справа · прыжок: кнопка");
                });
            } catch (Exception e) {
                runOnUiThread(() -> hud.setText("Не удалось загрузить 3D-мир:\n" + e.getMessage()));
            }
        });
    }

    @Override protected void onPause() {
        super.onPause();
        if (worldView != null) worldView.onPause();
    }

    @Override protected void onResume() {
        super.onResume();
        if (worldView != null) worldView.onResume();
    }

    @Override protected void onDestroy() {
        loader.shutdownNow();
        super.onDestroy();
    }

    private static long key(int x, int z) {
        return (((long)x) << 32) ^ (z & 0xffffffffL);
    }

    private static final class BlockTarget {
        final int x, y, z, placeX, placeY, placeZ, blockId;
        BlockTarget(int x, int y, int z, int placeX, int placeY, int placeZ, int blockId) {
            this.x=x; this.y=y; this.z=z;
            this.placeX=placeX; this.placeY=placeY; this.placeZ=placeZ;
            this.blockId=blockId;
        }
    }

    private static final class ChunkData {
        final int x, z;
        final short[] ids = new short[16 * 16 * 256];

        ChunkData(int x, int z) { this.x = x; this.z = z; }

        static ChunkData fromJson(JSONObject json) {
            JSONObject pos = json.optJSONObject("chunk");
            if (pos == null) throw new IllegalArgumentException("Invalid chunk payload");
            int cx = pos.optInt("x");
            int cz = pos.optInt("z");
            ChunkData result = new ChunkData(cx, cz);
            JSONArray sections = json.optJSONArray("sections");
            if (sections == null) return result;
            for (int s = 0; s < sections.length(); s++) {
                JSONObject section = sections.optJSONObject(s);
                if (section == null) continue;
                int sy = section.optInt("y", -1);
                if (sy < 0 || sy >= 16) continue;
                byte[] blocks = decode(section.optString("blocks", ""));
                byte[] add = decode(section.optString("add", ""));
                if (blocks.length != 4096) continue;
                int base = sy * 4096;
                for (int i = 0; i < 4096; i++) {
                    int id = blocks[i] & 0xff;
                    if (add.length >= 2048) {
                        int v = add[i >> 1] & 0xff;
                        id |= ((i & 1) == 0 ? (v & 15) : (v >>> 4)) << 8;
                    }
                    result.ids[base + i] = (short)id;
                }
            }
            JSONArray overrides = json.optJSONArray("overrides");
            if (overrides != null) {
                for (int i = 0; i < overrides.length(); i++) {
                    JSONObject item = overrides.optJSONObject(i);
                    if (item == null) continue;
                    int ox = item.optInt("x");
                    int oy = item.optInt("y");
                    int oz = item.optInt("z");
                    if (Math.floorDiv(ox,16) == cx && Math.floorDiv(oz,16) == cz &&
                            oy >= 0 && oy <= 255) {
                        result.set(Math.floorMod(ox,16), oy, Math.floorMod(oz,16), item.optInt("block_id"));
                    }
                }
            }
            return result;
        }

        private static byte[] decode(String value) {
            if (value == null || value.isEmpty()) return new byte[0];
            try { return Base64.decode(value, Base64.DEFAULT); }
            catch (IllegalArgumentException ex) { return new byte[0]; }
        }

        int get(int lx, int y, int lz) {
            if (y < 0 || y > 255 || lx < 0 || lx > 15 || lz < 0 || lz > 15) return 0;
            return ids[y * 256 + lz * 16 + lx] & 0xffff;
        }

        void set(int lx, int y, int lz, int id) {
            if (y < 0 || y > 255 || lx < 0 || lx > 15 || lz < 0 || lz > 15) return;
            ids[y * 256 + lz * 16 + lx] = (short)(id & 0xffff);
        }
    }

    private static final class WorldView extends GLSurfaceView {
        private final Renderer3D renderer;
        private int leftId = -1, rightId = -1;
        private float leftX, leftY, leftForward, leftStrafe;
        private float rightX, rightY;

        WorldView(Activity activity) {
            super(activity);
            setEGLContextClientVersion(2);
            renderer = new Renderer3D();
            setRenderer(renderer);
            setRenderMode(GLSurfaceView.RENDERMODE_CONTINUOUSLY);
            setFocusable(true);
        }

        void setWorld(Map<Long, ChunkData> chunks, float x, float y, float z, float yaw) {
            queueEvent(() -> renderer.setWorld(chunks, x, y, z, yaw));
        }

        void jump() { queueEvent(renderer::jump); }

        BlockTarget getTarget() { return renderer.lastTarget; }

        void setLocalBlock(int x, int y, int z, int blockId) {
            queueEvent(() -> renderer.setLocalBlock(x, y, z, blockId));
        }

        @Override public boolean onTouchEvent(MotionEvent event) {
            int action = event.getActionMasked();
            int index = event.getActionIndex();
            int id = event.getPointerId(index);
            float x = event.getX(index), y = event.getY(index);
            float w = getWidth();

            if (action == MotionEvent.ACTION_DOWN || action == MotionEvent.ACTION_POINTER_DOWN) {
                if (x < w * 0.46f && leftId == -1) {
                    leftId = id; leftX = x; leftY = y;
                    leftForward = 0; leftStrafe = 0;
                } else if (rightId == -1) {
                    rightId = id; rightX = x; rightY = y;
                }
                return true;
            }
            if (action == MotionEvent.ACTION_MOVE) {
                for (int i = 0; i < event.getPointerCount(); i++) {
                    int pid = event.getPointerId(i);
                    float px = event.getX(i), py = event.getY(i);
                    if (pid == leftId) {
                        leftStrafe = clamp((px - leftX) / dp(62));
                        leftForward = clamp((leftY - py) / dp(62));
                        renderer.setMove(leftForward, leftStrafe);
                    } else if (pid == rightId) {
                        float dx = px - rightX, dy = py - rightY;
                        rightX = px; rightY = py;
                        renderer.turn(dx * 0.23f, -dy * 0.20f);
                    }
                }
                return true;
            }
            if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_POINTER_UP || action == MotionEvent.ACTION_CANCEL) {
                if (id == leftId || action == MotionEvent.ACTION_CANCEL) {
                    leftId = -1; leftForward = 0; leftStrafe = 0;
                    renderer.setMove(0, 0);
                }
                if (id == rightId || action == MotionEvent.ACTION_CANCEL) rightId = -1;
                return true;
            }
            return true;
        }

        private static float clamp(float v) { return Math.max(-1f, Math.min(1f, v)); }
        private float dp(float v) { return v * getResources().getDisplayMetrics().density; }
    }

    private static final class Renderer3D implements GLSurfaceView.Renderer {
        private final float[] projection = new float[16];
        private final float[] view = new float[16];
        private final float[] mvp = new float[16];
        private Map<Long, ChunkData> chunks;
        private float[] vertices;
        private int program, posHandle, colorHandle, matrixHandle;
        private FloatBuffer vertexBuffer;
        private int vertexCount;
        private boolean meshReady;
        private float playerX, playerY, playerZ, yaw, pitch = -8f;
        private float meshOriginX, meshOriginZ;
        private float moveForward, moveStrafe, verticalVelocity;
        private long lastFrame;
        volatile BlockTarget lastTarget;

        void setLocalBlock(int x, int y, int z, int blockId) {
            ChunkData c = chunks == null ? null : chunks.get(key(Math.floorDiv(x,16), Math.floorDiv(z,16)));
            if (c == null) return;
            c.set(Math.floorMod(x,16), y, Math.floorMod(z,16), blockId);
            meshReady = false;
        }

        void setWorld(Map<Long, ChunkData> data, float x, float y, float z, float startYaw) {
            chunks = data;
            playerX = x + 0.5f;
            playerY = y + 1.62f;
            playerZ = z + 0.5f;
            yaw = startYaw;
            pitch = -8f;
            meshReady = false;
        }

        void setMove(float forward, float strafe) {
            moveForward = forward;
            moveStrafe = strafe;
        }

        void turn(float dx, float dy) {
            yaw += dx;
            pitch = Math.max(-75f, Math.min(75f, pitch + dy));
        }

        void jump() {
            if (Math.abs(verticalVelocity) < 0.05f) verticalVelocity = 5.2f;
        }

        @Override public void onSurfaceCreated(GL10 gl, EGLConfig config) {
            GLES20.glClearColor(0.48f, 0.69f, 0.91f, 1f);
            GLES20.glEnable(GLES20.GL_DEPTH_TEST);
            String vertexShader =
                    "attribute vec3 aPos; attribute vec3 aColor; uniform mat4 uMVP;" +
                    "varying vec3 vColor; void main(){ gl_Position=uMVP*vec4(aPos,1.0); vColor=aColor; }";
            String fragmentShader =
                    "precision mediump float; varying vec3 vColor;" +
                    "void main(){ gl_FragColor=vec4(vColor,1.0); }";
            int vs = compile(GLES20.GL_VERTEX_SHADER, vertexShader);
            int fs = compile(GLES20.GL_FRAGMENT_SHADER, fragmentShader);
            program = GLES20.glCreateProgram();
            GLES20.glAttachShader(program, vs);
            GLES20.glAttachShader(program, fs);
            GLES20.glLinkProgram(program);
            posHandle = GLES20.glGetAttribLocation(program, "aPos");
            colorHandle = GLES20.glGetAttribLocation(program, "aColor");
            matrixHandle = GLES20.glGetUniformLocation(program, "uMVP");
            lastFrame = System.nanoTime();
        }

        private int compile(int type, String src) {
            int shader = GLES20.glCreateShader(type);
            GLES20.glShaderSource(shader, src);
            GLES20.glCompileShader(shader);
            int[] ok = new int[1];
            GLES20.glGetShaderiv(shader, GLES20.GL_COMPILE_STATUS, ok, 0);
            if (ok[0] == 0) throw new IllegalStateException(GLES20.glGetShaderInfoLog(shader));
            return shader;
        }

        @Override public void onSurfaceChanged(GL10 gl, int width, int height) {
            GLES20.glViewport(0, 0, width, height);
            Matrix.perspectiveM(projection, 0, 68f, (float)width / Math.max(1, height), 0.08f, 190f);
        }

        @Override public void onDrawFrame(GL10 gl) {
            long now = System.nanoTime();
            float dt = Math.min(0.05f, Math.max(0.001f, (now - lastFrame) / 1_000_000_000f));
            lastFrame = now;
            GLES20.glClear(GLES20.GL_COLOR_BUFFER_BIT | GLES20.GL_DEPTH_BUFFER_BIT);
            if (chunks == null || chunks.isEmpty()) return;
            if (!meshReady) buildMesh();

            updatePlayer(dt);
            float yr = (float)Math.toRadians(yaw);
            float pr = (float)Math.toRadians(pitch);
            float fx = -(float)Math.sin(yr) * (float)Math.cos(pr);
            float fy = (float)Math.sin(pr);
            float fz = (float)Math.cos(yr) * (float)Math.cos(pr);
            updateTarget(fx, fy, fz);
            float cameraX = playerX - meshOriginX;
            float cameraZ = playerZ - meshOriginZ;
            Matrix.setLookAtM(view, 0,
                    cameraX, playerY, cameraZ,
                    cameraX + fx, playerY + fy, cameraZ + fz,
                    0f, 1f, 0f);
            Matrix.multiplyMM(mvp, 0, projection, 0, view, 0);

            GLES20.glUseProgram(program);
            if (vertexBuffer != null && vertexCount > 0) {
                vertexBuffer.position(0);
                GLES20.glEnableVertexAttribArray(posHandle);
                GLES20.glVertexAttribPointer(posHandle, 3, GLES20.GL_FLOAT, false, 24, vertexBuffer);
                vertexBuffer.position(3);
                GLES20.glEnableVertexAttribArray(colorHandle);
                GLES20.glVertexAttribPointer(colorHandle, 3, GLES20.GL_FLOAT, false, 24, vertexBuffer);
                GLES20.glUniformMatrix4fv(matrixHandle, 1, false, mvp, 0);
                GLES20.glDrawArrays(GLES20.GL_TRIANGLES, 0, vertexCount);
                GLES20.glDisableVertexAttribArray(posHandle);
                GLES20.glDisableVertexAttribArray(colorHandle);
            }
        }

        private void updateTarget(float fx, float fy, float fz) {
            int previousX = (int)Math.floor(playerX);
            int previousY = (int)Math.floor(playerY);
            int previousZ = (int)Math.floor(playerZ);
            lastTarget = null;
            for (float distance = 0.15f; distance <= 5.5f; distance += 0.08f) {
                int x = (int)Math.floor(playerX + fx * distance);
                int y = (int)Math.floor(playerY + fy * distance);
                int z = (int)Math.floor(playerZ + fz * distance);
                int id = blockAt(x, y, z);
                if (id != 0) {
                    lastTarget = new BlockTarget(x, y, z, previousX, previousY, previousZ, id);
                    return;
                }
                previousX = x; previousY = y; previousZ = z;
            }
        }

        private void updatePlayer(float dt) {
            float yr = (float)Math.toRadians(yaw);
            float forwardX = -(float)Math.sin(yr);
            float forwardZ = (float)Math.cos(yr);
            float rightX = (float)Math.cos(yr);
            float rightZ = (float)Math.sin(yr);
            float dx = (forwardX * moveForward + rightX * moveStrafe) * 3.2f * dt;
            float dz = (forwardZ * moveForward + rightZ * moveStrafe) * 3.2f * dt;
            float nextX = playerX + dx;
            float nextZ = playerZ + dz;
            int feetY = (int)Math.floor(playerY - 1.55f);
            if (blockAt((int)Math.floor(nextX), feetY, (int)Math.floor(playerZ)) == 0) playerX = nextX;
            if (blockAt((int)Math.floor(playerX), feetY, (int)Math.floor(nextZ)) == 0) playerZ = nextZ;

            verticalVelocity -= 12f * dt;
            float nextY = playerY + verticalVelocity * dt;
            int ground = findGround((int)Math.floor(playerX), (int)Math.floor(playerZ));
            float floorEye = ground + 1.62f;
            if (nextY < floorEye) {
                playerY = floorEye;
                verticalVelocity = 0f;
            } else {
                playerY = nextY;
            }
        }

        private int findGround(int x, int z) {
            int start = Math.min(255, Math.max(90, (int)playerY + 6));
            for (int y = start; y >= 0; y--) if (blockAt(x, y, z) != 0) return y + 1;
            return 0;
        }

        private int blockAt(int x, int y, int z) {
            if (y < 0 || y > 255) return 0;
            int cx = Math.floorDiv(x, 16);
            int cz = Math.floorDiv(z, 16);
            ChunkData c = chunks.get(key(cx, cz));
            return c == null ? 0 : c.get(Math.floorMod(x, 16), y, Math.floorMod(z, 16));
        }

        private void buildMesh() {
            FloatBuilder out = new FloatBuilder(180000);
            float originX = playerX;
            float originZ = playerZ;
            meshOriginX = originX;
            meshOriginZ = originZ;
            int yMin = Math.max(0, (int)playerY - 24);
            int yMax = Math.min(255, (int)playerY + 44);
            for (ChunkData c : chunks.values()) {
                for (int y = yMin; y <= yMax; y++) {
                    for (int z = 0; z < 16; z++) {
                        for (int x = 0; x < 16; x++) {
                            int id = c.get(x, y, z);
                            if (id == 0) continue;
                            int wx = c.x * 16 + x;
                            int wz = c.z * 16 + z;
                            float x0 = wx - originX;
                            float x1 = x0 + 1f;
                            float y0 = y;
                            float y1 = y + 1f;
                            float z0 = wz - originZ;
                            float z1 = z0 + 1f;
                            float[] rgb = colorFor(id);
                            if (blockAt(wx, y + 1, wz) == 0)
                                face(out, x0,y1,z0, x1,y1,z0, x1,y1,z1, x0,y1,z1, rgb, 1.00f);
                            if (blockAt(wx, y - 1, wz) == 0)
                                face(out, x0,y0,z1, x1,y0,z1, x1,y0,z0, x0,y0,z0, rgb, 0.48f);
                            if (blockAt(wx, y, wz - 1) == 0)
                                face(out, x0,y0,z0, x1,y0,z0, x1,y1,z0, x0,y1,z0, rgb, 0.75f);
                            if (blockAt(wx, y, wz + 1) == 0)
                                face(out, x1,y0,z1, x0,y0,z1, x0,y1,z1, x1,y1,z1, rgb, 0.82f);
                            if (blockAt(wx - 1, y, wz) == 0)
                                face(out, x0,y0,z1, x0,y0,z0, x0,y1,z0, x0,y1,z1, rgb, 0.67f);
                            if (blockAt(wx + 1, y, wz) == 0)
                                face(out, x1,y0,z0, x1,y0,z1, x1,y1,z1, x1,y1,z0, rgb, 0.88f);
                        }
                    }
                }
            }
            vertices = out.toArray();
            vertexCount = vertices.length / 6;
            ByteBuffer bb = ByteBuffer.allocateDirect(vertices.length * 4).order(ByteOrder.nativeOrder());
            vertexBuffer = bb.asFloatBuffer();
            vertexBuffer.put(vertices).position(0);
            meshReady = true;
        }

        private static void face(FloatBuilder b,
                float ax,float ay,float az, float bx,float by,float bz,
                float cx,float cy,float cz, float dx,float dy,float dz,
                float[] c, float shade) {
            b.vertex(ax,ay,az,c[0]*shade,c[1]*shade,c[2]*shade);
            b.vertex(bx,by,bz,c[0]*shade,c[1]*shade,c[2]*shade);
            b.vertex(cx,cy,cz,c[0]*shade,c[1]*shade,c[2]*shade);
            b.vertex(ax,ay,az,c[0]*shade,c[1]*shade,c[2]*shade);
            b.vertex(cx,cy,cz,c[0]*shade,c[1]*shade,c[2]*shade);
            b.vertex(dx,dy,dz,c[0]*shade,c[1]*shade,c[2]*shade);
        }

        private static float[] colorFor(int id) {
            switch (id) {
                case 1: return new float[]{0.52f,0.54f,0.55f};
                case 2: return new float[]{0.35f,0.66f,0.25f};
                case 3: return new float[]{0.48f,0.31f,0.17f};
                case 4: return new float[]{0.42f,0.44f,0.44f};
                case 5: return new float[]{0.65f,0.48f,0.25f};
                case 7: return new float[]{0.19f,0.20f,0.20f};
                case 8: case 9: return new float[]{0.22f,0.46f,0.82f};
                case 10: case 11: return new float[]{0.95f,0.40f,0.08f};
                case 12: return new float[]{0.83f,0.76f,0.54f};
                case 13: return new float[]{0.54f,0.52f,0.49f};
                case 14: return new float[]{0.92f,0.79f,0.22f};
                case 15: return new float[]{0.72f,0.73f,0.72f};
                case 16: return new float[]{0.24f,0.24f,0.24f};
                case 17: return new float[]{0.42f,0.29f,0.15f};
                case 18: return new float[]{0.22f,0.48f,0.19f};
                case 20: return new float[]{0.68f,0.84f,0.88f};
                case 24: return new float[]{0.78f,0.69f,0.48f};
                case 35: return new float[]{0.80f,0.78f,0.72f};
                case 41: return new float[]{0.95f,0.76f,0.12f};
                case 42: return new float[]{0.70f,0.73f,0.75f};
                case 45: return new float[]{0.62f,0.25f,0.20f};
                case 49: return new float[]{0.16f,0.12f,0.23f};
                case 56: return new float[]{0.20f,0.82f,0.86f};
                case 57: return new float[]{0.18f,0.76f,0.80f};
                case 79: return new float[]{0.72f,0.84f,0.95f};
                case 80: return new float[]{0.94f,0.96f,0.98f};
                case 82: return new float[]{0.54f,0.46f,0.30f};
                case 87: return new float[]{0.47f,0.18f,0.16f};
                default:
                    float r = 0.34f + ((id * 37) % 53) / 100f;
                    float g = 0.32f + ((id * 19) % 47) / 100f;
                    float b = 0.30f + ((id * 11) % 41) / 100f;
                    return new float[]{Math.min(0.92f,r),Math.min(0.90f,g),Math.min(0.88f,b)};
            }
        }
    }

    private static final class FloatBuilder {
        private float[] data;
        private int size;
        FloatBuilder(int initial) { data = new float[initial]; }
        void vertex(float x,float y,float z,float r,float g,float b) {
            ensure(6);
            data[size++]=x; data[size++]=y; data[size++]=z;
            data[size++]=r; data[size++]=g; data[size++]=b;
        }
        private void ensure(int n) {
            if (size+n > data.length) {
                float[] larger = new float[Math.max(data.length*2,size+n)];
                System.arraycopy(data,0,larger,0,size);
                data=larger;
            }
        }
        float[] toArray() {
            float[] result=new float[size];
            System.arraycopy(data,0,result,0,size);
            return result;
        }
    }
}