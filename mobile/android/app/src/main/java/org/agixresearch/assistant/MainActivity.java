package org.agixresearch.assistant;

import android.app.Activity;
import android.app.AlertDialog;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.view.inputmethod.EditorInfo;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.content.SharedPreferences;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public final class MainActivity extends Activity {
    private static final String PREFS = "agi_xat";
    private static final String DEFAULT_URL = "";
    private final ExecutorService io = Executors.newSingleThreadExecutor();
    private LinearLayout transcript;
    private ScrollView scroll;
    private EditText prompt;
    private TextView status;
    private String sessionId = "";
    private String baseUrl = DEFAULT_URL;
    private String apiToken = "";
    private SharedPreferences prefs;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        prefs = getSharedPreferences(PREFS, MODE_PRIVATE);
        baseUrl = prefs.getString("base_url", DEFAULT_URL);
        apiToken = prefs.getString("api_token", "");
        sessionId = prefs.getString("session_id", "");
        buildUi();
        append("AGI-XAT Research Assistant", "Independent Android client. Connect it to your own PROMETHEUS backend to ask research questions.");
        append("Backend", baseUrl.isEmpty() ? "No server configured. Open Settings and enter your PROMETHEUS backend URL." : "Current endpoint: " + baseUrl);
        checkBackend(true);
    }

    private void buildUi() {
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(16), dp(12), dp(16), dp(12));
        root.setBackgroundColor(0xFFF5F6F8);

        LinearLayout header = new LinearLayout(this);
        header.setGravity(Gravity.CENTER_VERTICAL);
        TextView title = new TextView(this);
        title.setText("AGI-XAT");
        title.setTextSize(23);
        title.setTextColor(0xFF111827);
        title.setTypeface(null, 1);
        header.addView(title, new LinearLayout.LayoutParams(0, -2, 1));
        Button settings = new Button(this);
        settings.setText("Settings");
        settings.setOnClickListener(v -> settingsDialog());
        header.addView(settings);
        root.addView(header);

        status = new TextView(this);
        status.setText("Connecting…");
        status.setTextColor(0xFF475569);
        status.setPadding(0, dp(5), 0, dp(8));
        root.addView(status);

        scroll = new ScrollView(this);
        scroll.setFillViewport(true);
        transcript = new LinearLayout(this);
        transcript.setOrientation(LinearLayout.VERTICAL);
        transcript.setPadding(dp(2), dp(4), dp(2), dp(8));
        scroll.addView(transcript);
        root.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));

        LinearLayout composer = new LinearLayout(this);
        composer.setGravity(Gravity.CENTER_VERTICAL);
        prompt = new EditText(this);
        prompt.setHint("Ask a research question…");
        prompt.setMinLines(1);
        prompt.setMaxLines(4);
        prompt.setImeOptions(EditorInfo.IME_ACTION_SEND);
        composer.addView(prompt, new LinearLayout.LayoutParams(0, -2, 1));
        Button send = new Button(this);
        send.setText("Send");
        send.setOnClickListener(v -> sendPrompt());
        composer.addView(send);
        prompt.setOnEditorActionListener((v, action, event) -> {
            if (action == EditorInfo.IME_ACTION_SEND) { sendPrompt(); return true; }
            return false;
        });
        root.addView(composer);
        setContentView(root);
    }

    private void settingsDialog() {
        LinearLayout fields = new LinearLayout(this);
        fields.setOrientation(LinearLayout.VERTICAL);
        fields.setPadding(dp(8), dp(4), dp(8), 0);
        EditText field = new EditText(this);
        field.setSingleLine(true);
        field.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_URI);
        field.setText(baseUrl);
        field.setHint("https://your-server.example.com");
        fields.addView(field);
        EditText tokenField = new EditText(this);
        tokenField.setSingleLine(true);
        tokenField.setInputType(android.text.InputType.TYPE_CLASS_TEXT | android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD);
        tokenField.setText(apiToken);
        tokenField.setHint("PROMETHEUS API access token");
        fields.addView(tokenField);
        new AlertDialog.Builder(this).setTitle("PROMETHEUS connection")
            .setMessage("Enter the HTTPS backend URL and the API access token configured on that server.")
            .setView(fields)
            .setNegativeButton("Cancel", null)
            .setPositiveButton("Save", (d, w) -> {
                String value = field.getText().toString().trim().replaceAll("/+$", "");
                if (!value.startsWith("http://") && !value.startsWith("https://")) {
                    status.setText("URL must start with http:// or https://");
                    return;
                }
                String token = tokenField.getText().toString().trim();
                if (token.isEmpty()) {
                    status.setText("An API access token is required.");
                    return;
                }
                baseUrl = value;
                apiToken = token;
                sessionId = "";
                prefs.edit().putString("base_url", baseUrl).putString("api_token", apiToken).remove("session_id").apply();
                append("Backend", "Endpoint and access token saved.");
                checkBackend(true);
            }).show();
    }

    private void checkBackend(boolean restoreHistory) {
        if (baseUrl.isEmpty()) { status.setText("Set backend URL in Settings to begin."); return; }
        status.setText("Checking backend…");
        io.execute(() -> {
            try {
                JSONObject health = request("GET", "/health", null);
                JSONObject ready = request("GET", "/ready", null);
                boolean readyFlag = ready.optBoolean("ready", false);
                runOnUiThread(() -> {
                    status.setText(readyFlag ? "Connected · " + ready.optString("model", "model ready")
                        : "Backend online · model configuration incomplete");
                    if (!readyFlag) {
                        String missing = ready.optString("message", "Configure a model provider on the backend.");
                        JSONArray required = ready.optJSONArray("missing_configuration");
                        if (required != null && required.length() > 0) {
                            StringBuilder names = new StringBuilder("Missing server settings: ");
                            for (int i = 0; i < required.length(); i++) {
                                if (i > 0) names.append(", ");
                                names.append(required.optString(i));
                            }
                            missing = names.toString();
                        }
                        append("Setup required", missing);
                    }
                });
                if (restoreHistory && !sessionId.isEmpty()) {
                    try {
                        JSONArray messages = requestArray("/sessions/" + sessionId + "/messages");
                        runOnUiThread(() -> {
                            for (int i = 0; i < messages.length(); i++) {
                                JSONObject m = messages.optJSONObject(i);
                                if (m != null) append(m.optString("role", "assistant"), m.optString("content", ""));
                            }
                        });
                    } catch (Exception ignored) {
                        sessionId = "";
                        prefs.edit().remove("session_id").apply();
                    }
                }
            } catch (Exception e) {
                runOnUiThread(() -> status.setText("Cannot reach backend: " + concise(e)));
            }
        });
    }

    private void sendPrompt() {
        String question = prompt.getText().toString().trim();
        if (question.isEmpty()) return;
        prompt.setText("");
        append("You", question);
        status.setText("Researching…");
        io.execute(() -> {
            try {
                if (sessionId.isEmpty()) {
                    JSONObject created = new JSONObject();
                    created.put("title", "AGI-XAT Research Session");
                    created.put("objective", question);
                    JSONObject session = request("POST", "/sessions", created);
                    sessionId = session.getString("id");
                    prefs.edit().putString("session_id", sessionId).apply();
                }
                JSONObject body = new JSONObject();
                body.put("prompt", question);
                body.put("session_id", sessionId);
                JSONObject result = request("POST", "/api/v1/research", body);
                String answer = result.optString("answer", "");
                if (answer.trim().isEmpty()) throw new Exception("The research service returned an empty answer.");
                runOnUiThread(() -> {
                    append("AGI-XAT · " + result.optString("model", "model"), answer);
                    status.setText("Answer received · " + result.optString("evidence_status", "unverified"));
                });
            } catch (Exception e) {
                runOnUiThread(() -> {
                    append("Request failed", concise(e) + "\nCheck the backend URL, provider configuration and server logs. Your question was not marked as completed.");
                    status.setText("Research request failed");
                });
            }
        });
    }

    private JSONObject request(String method, String path, JSONObject body) throws Exception {
        HttpURLConnection c = open(method, path, body);
        try {
            String text = read(c.getResponseCode() >= 400 ? c.getErrorStream() : c.getInputStream());
            JSONObject json = new JSONObject(text);
            if (c.getResponseCode() >= 400) throw new Exception(json.optString("detail", "HTTP " + c.getResponseCode()));
            return json;
        } finally { c.disconnect(); }
    }

    private JSONArray requestArray(String path) throws Exception {
        HttpURLConnection c = open("GET", path, null);
        try {
            int code = c.getResponseCode();
            String text = read(code >= 400 ? c.getErrorStream() : c.getInputStream());
            if (code >= 400) throw new Exception("HTTP " + code + ": " + text);
            return new JSONArray(text);
        } finally { c.disconnect(); }
    }

    private HttpURLConnection open(String method, String path, JSONObject body) throws Exception {
        URL url = new URL(baseUrl + path);
        HttpURLConnection c = (HttpURLConnection) url.openConnection();
        c.setRequestMethod(method);
        c.setConnectTimeout(12000);
        c.setReadTimeout(120000);
        c.setRequestProperty("Accept", "application/json");
        if (!apiToken.isEmpty()) c.setRequestProperty("Authorization", "Bearer " + apiToken);
        if (body != null) {
            c.setDoOutput(true);
            c.setRequestProperty("Content-Type", "application/json; charset=utf-8");
            try (OutputStream out = c.getOutputStream()) {
                out.write(body.toString().getBytes(StandardCharsets.UTF_8));
            }
        }
        return c;
    }

    private String read(InputStream stream) throws Exception {
        if (stream == null) return "";
        try (BufferedReader reader = new BufferedReader(new InputStreamReader(stream, StandardCharsets.UTF_8))) {
            StringBuilder b = new StringBuilder();
            String line;
            while ((line = reader.readLine()) != null) b.append(line);
            return b.toString();
        }
    }

    private void append(String who, String message) {
        TextView bubble = new TextView(this);
        bubble.setText(who + "\n" + message);
        bubble.setTextSize(15);
        bubble.setTextColor(0xFF111827);
        bubble.setPadding(dp(12), dp(10), dp(12), dp(10));
        bubble.setBackgroundColor(who.equals("You") ? 0xFFE0E7FF : 0xFFFFFFFF);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, -2);
        lp.setMargins(0, dp(4), 0, dp(4));
        transcript.addView(bubble, lp);
        scroll.post(() -> scroll.fullScroll(View.FOCUS_DOWN));
    }

    private String concise(Exception e) {
        String m = e.getMessage();
        return m == null ? e.getClass().getSimpleName() : m;
    }
    private int dp(int value) { return (int)(value * getResources().getDisplayMetrics().density + 0.5f); }

    @Override protected void onDestroy() {
        super.onDestroy();
        io.shutdownNow();
    }
}
