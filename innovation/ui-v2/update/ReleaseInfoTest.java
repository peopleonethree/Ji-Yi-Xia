package com.todaytodo.app;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

public final class ReleaseInfoTest {
    private static final String TAG = "v1.0.68-ui11-cover";
    private static final String NAME = "Ji-Yi-Xia-" + TAG + ".apk";
    private static final String URL = "https://github.com/peopleonethree/Ji-Yi-Xia/releases/download/" + TAG + "/" + NAME;
    private static final String HASH = "bbd31d0e2cc59f4a083146eda16e5a4bf5c511ede693c4d90b70bfc17e5c55f8";

    private static JSONObject asset() throws JSONException {
        return new JSONObject().put("name", NAME).put("size", 596464950).put("digest", "sha256:" + HASH)
                .put("browser_download_url", URL).put("state", "uploaded");
    }

    private static JSONObject release(JSONObject asset) throws JSONException {
        return new JSONObject().put("tag_name", TAG).put("assets", new JSONArray().put(asset));
    }

    private static void reject(JSONObject data) throws Exception {
        try {
            ReleaseInfo.parse(data);
        } catch (JSONException expected) {
            return;
        }
        throw new AssertionError("Accepted invalid release metadata");
    }

    private static void rejectLab(JSONObject data) throws Exception {
        try {
            ReleaseInfo.parse(data, true);
        } catch (JSONException expected) {
            return;
        }
        throw new AssertionError("Accepted invalid lab release metadata");
    }

    public static void main(String[] ignored) throws Exception {
        ReleaseInfo parsed = ReleaseInfo.parse(release(asset()));
        assert parsed.hash.equals(HASH) && parsed.downloadUrl().equals(URL) && parsed.size == 596464950;
        assert ReleaseInfo.newer(TAG, "1.0.68-ui11");
        assert !ReleaseInfo.newer(TAG, "1.0.68-ui11-cover");
        assert !ReleaseInfo.newer(TAG, "1.0.68-ui12");
        assert ReleaseInfo.newer("v1.0.68-ui10", "1.0.68-ui9");
        assert ReleaseInfo.newer("v1.0.69", TAG);
        assert !ReleaseInfo.newer("v1.0.68-ui13","1.0.68-lab26");
        assert !ReleaseInfo.newer("v1.0.68-lab27","1.0.68-ui15");
        assert !ReleaseInfo.newer("v1.0.68-lab26","1.0.68-lab26");
        assert !ReleaseInfo.newer("v1.0.68-lab7","1.0.68-lab26");
        assert ReleaseInfo.newer("v1.0.68-lab26","1.0.68-lab25");
        JSONObject lab = new JSONObject(release(asset()).toString().replace(TAG,"v1.0.68-lab26")).put("prerelease",true);
        assert ReleaseInfo.parse(lab,true).hash.equals(HASH);
        assert ReleaseInfo.selectLab(new JSONArray().put(lab).put(release(asset())).put(new JSONObject(lab.toString().replace("lab26","lab7")))) == lab;
        reject(lab);
        reject(release(asset()).put("prerelease", true));
        reject(release(asset()).put("draft", true));
        reject(release(asset().put("digest", "sha256:bad")));
        reject(release(asset().put("size", 0)));
        reject(release(asset().put("browser_download_url", "https://example.com/" + NAME)));
        reject(release(asset().put("name", "other.apk")));
        reject(release(asset().put("state", "new")));
        JSONObject plainLab = new JSONObject(lab.toString().replace("Ji-Yi-Xia-v1.0.68-lab26.apk", "Ji-Yi-Xia-1.0.68-lab26.apk"));
        assert ReleaseInfo.parse(plainLab, true).name.equals("Ji-Yi-Xia-1.0.68-lab26.apk");
        JSONObject shortLab = new JSONObject(lab.toString().replace("Ji-Yi-Xia-v1.0.68-lab26.apk", "Ji-Yi-Xia-lab26.apk"));
        assert ReleaseInfo.parse(shortLab, true).name.equals("Ji-Yi-Xia-lab26.apk");
        rejectLab(new JSONObject(lab.toString().replace("Ji-Yi-Xia-v1.0.68-lab26.apk", "TodayTodo-1.0.68-lab26.apk")));
        String feed = "<id>tag:github.com,2008:https://github.com/peopleonethree/Ji-Yi-Xia/releases</id>"
                + "<entry><id>tag:github.com,2008:Repository/1471483279/v1.0.68-ui15</id></entry>"
                + "<entry><id>tag:github.com,2008:Repository/1471483279/v1.0.68-lab1</id></entry>"
                + "<entry><id>tag:github.com,2008:Repository/1471483279/v1.0.68-ui11-cover</id></entry>"
                + "<entry><id>tag:github.com,2008:Repository/1471483279/v1.0.68-lab7</id></entry>"
                + "<entry><id>tag:github.com,2008:Repository/1471483279/rolling</id></entry>";
        assert "v1.0.68-lab7".equals(ReleaseInfo.atomTag(feed, true));
        assert "v1.0.68-ui15".equals(ReleaseInfo.atomTag(feed, false));
        assert ReleaseInfo.atomTag("<feed></feed>", true) == null;
        assert "v1.0.68-ui15".equals(ReleaseInfo.tagFromUrl("https://github.com/peopleonethree/Ji-Yi-Xia/releases/tag/v1.0.68-ui15"));
        assert ReleaseInfo.tagFromUrl("https://github.com/other/Ji-Yi-Xia/releases/tag/v1.0.68-ui15") == null;
        assert ReleaseInfo.tagFromUrl("https://evil.example/peopleonethree/Ji-Yi-Xia/releases/tag/v1.0.68-ui15") == null;
        assert ReleaseInfo.tagFromUrl("https://github.com/peopleonethree/Ji-Yi-Xia/releases/tag/latest") == null;
        assert ReleaseInfo.tagFromUrl(null) == null;
        String page = "<li><a href=\"/peopleonethree/Ji-Yi-Xia/releases/download/" + TAG + "/" + NAME + "\" rel=\"nofollow\">"
                + "<span class=\"text-bold\">" + NAME + "</span></a>"
                + "<span>sha256:" + HASH + "</span></li>"
                + "<li><a href=\"/peopleonethree/Ji-Yi-Xia/archive/refs/tags/" + TAG + ".zip\"><span>Source code</span></a></li>"
                + "<li><a href=\"/peopleonethree/Ji-Yi-Xia/releases/download/v1.0.68-lab7/other.apk\"><span>other</span></a>"
                + "<span>sha256:" + HASH + "</span></li>";
        JSONArray web = ReleaseInfo.webAssets(TAG, page);
        assert web.length() == 1;
        JSONObject built = new JSONObject().put("tag_name", TAG).put("assets", web);
        reject(built);
        web.getJSONObject(0).put("size", 596464950);
        ReleaseInfo mirrored = ReleaseInfo.parse(built);
        assert mirrored.name.equals(NAME) && mirrored.downloadUrl().equals(URL) && mirrored.size == 596464950 && mirrored.hash.equals(HASH);
        System.out.println("Release metadata and version checks passed");
    }
}

