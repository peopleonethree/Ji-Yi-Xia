package com.todaytodo.app;

import org.json.JSONException;
import org.json.JSONObject;
import org.json.JSONArray;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URI;
import java.net.URL;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

final class ReleaseInfo {
    static final String API = "https://api.github.com/repos/peopleonethree/Ji-Yi-Xia/releases/latest";
    private static final String DOWNLOAD =
            "https://github.com/peopleonethree/Ji-Yi-Xia/releases/download/";
    private static final String ATOM = "https://github.com/peopleonethree/Ji-Yi-Xia/releases.atom";
    private static final String LATEST = "https://github.com/peopleonethree/Ji-Yi-Xia/releases/latest";
    private static final String EXPANDED = "https://github.com/peopleonethree/Ji-Yi-Xia/releases/expanded_assets/";
    private static final Pattern TAG = Pattern.compile(
            "v?([0-9]{1,6})\\.([0-9]{1,6})\\.([0-9]{1,6})(?:-ui([0-9]{1,6})(-cover)?)?");
    private static final Pattern ATOM_ENTRY = Pattern.compile(
            "<id>tag:github\\.com,2008:Repository/[0-9]+/([^<]+)</id>");
    private static final Pattern RELEASE_URL = Pattern.compile(
            "https://github\\.com/peopleonethree/Ji-Yi-Xia/releases/tag/([A-Za-z0-9._-]+)");
    private static final Pattern DOWNLOAD_LINK = Pattern.compile(
            "<a href=\"(/peopleonethree/Ji-Yi-Xia/releases/download/([^/\"]+)/([^\"/]+))\"");
    private static final Pattern DIGEST = Pattern.compile("sha256:[a-f0-9]{64}");

    static final String LAB_API=API.replace("/latest","?per_page=100");
    private static final Pattern LAB=Pattern.compile("v?([0-9]{1,6})[.]([0-9]{1,6})[.]([0-9]{1,6})-lab([0-9]{1,6})");

    static JSONObject selectLab(JSONArray releases) throws JSONException {
        JSONObject best=null;
        for(int i=0;i<releases.length();i++){
            JSONObject r=releases.getJSONObject(i);
            String tag=r.optString("tag_name");
            if(!r.optBoolean("prerelease") || r.optBoolean("draft") || !tag.startsWith("v") || !LAB.matcher(tag).matches())continue;
            if(best==null || newer(tag,best.getString("tag_name"))) best=r;
        }
        return best;
    }

    final String tag;
    final String name;
    final String hash;
    final long size;

    private ReleaseInfo(String tag, String name, String hash, long size) {
        this.tag = tag;
        this.name = name;
        this.hash = hash;
        this.size = size;
    }

    static ReleaseInfo parse(JSONObject release) throws JSONException {
        return parse(release,false);
    }

    static ReleaseInfo parse(JSONObject release,boolean lab) throws JSONException {
        String tag = release.getString("tag_name");
        version(tag);
        if (!tag.startsWith("v") || release.optBoolean("draft") || release.optBoolean("prerelease") != lab || LAB.matcher(tag).matches() != lab) {
            throw new JSONException("安装包与当前渠道不匹配");
        }
        String name = "Ji-Yi-Xia-" + tag + ".apk";
        JSONArray assets = release.getJSONArray("assets");
        for (int i = 0; i < assets.length(); i++) {
            JSONObject asset = assets.getJSONObject(i);
            String actual=asset.optString("name");
            if(!name.equals(actual) && !(lab && (("Ji-Yi-Xia-"+tag.substring(tag.indexOf("lab"))+".apk").equals(actual)
                    || ("Ji-Yi-Xia-"+tag.substring(1)+".apk").equals(actual))))continue;
            name=actual;
            String hash = asset.optString("digest");
            long size = asset.optLong("size");
            if (!"uploaded".equals(asset.optString("state")) || size <= 0
                    || !hash.matches("sha256:[a-f0-9]{64}")
                    || !(DOWNLOAD + tag + "/" + name).equals(asset.optString("browser_download_url"))) {
                throw new JSONException("安装包的下载信息不完整");
            }
            return new ReleaseInfo(tag, name, hash.substring(7), size);
        }
        throw new JSONException("当前版本还没有可下载的 APK");
    }

    String downloadUrl() {
        return DOWNLOAD + tag + "/" + name;
    }

    static boolean newer(String candidate, String current) throws JSONException {
        if(LAB.matcher(candidate).matches()!=LAB.matcher(current).matches())return false;
        int[] a = version(candidate);
        int[] b = version(current);
        for (int i = 0; i < a.length; i++) {
            if (a[i] != b[i]) return a[i] > b[i];
        }
        return false;
    }

    private static int[] version(String value) throws JSONException {
        Matcher test = LAB.matcher(value);
        if(test.matches())return new int[]{Integer.parseInt(test.group(1)),Integer.parseInt(test.group(2)),Integer.parseInt(test.group(3)),Integer.parseInt(test.group(4))};
        Matcher match = TAG.matcher(value);
        if (!match.matches()) throw new JSONException("无法识别版本号 " + value);
        int[] result = new int[6];
        for (int i = 0; i < 3; i++) result[i] = Integer.parseInt(match.group(i + 1));
        // A plain version is newer than a UI revision of the same release.
        result[3] = match.group(4) == null ? 1 : 0;
        if (match.group(4) != null) result[4] = Integer.parseInt(match.group(4));
        result[5] = match.group(5) == null ? 0 : 1;
        return result;
    }

    static String atomTag(String feed, boolean lab) throws JSONException {
        Matcher entry = ATOM_ENTRY.matcher(feed);
        String best = null;
        while (entry.find()) {
            String tag = entry.group(1);
            if (!tag.startsWith("v") || LAB.matcher(tag).matches() != lab || (!lab && !TAG.matcher(tag).matches())) continue;
            if (best == null || newer(tag, best)) best = tag;
        }
        return best;
    }

    static String tagFromUrl(String value) {
        if (value == null) return null;
        Matcher match = RELEASE_URL.matcher(value);
        if (!match.matches()) return null;
        String tag = match.group(1);
        try {
            if (!tag.startsWith("v")) return null;
            version(tag);
            return tag;
        } catch (JSONException error) {
            return null;
        }
    }

    static JSONArray webAssets(String tag, String html) throws JSONException {
        JSONArray assets = new JSONArray();
        Matcher link = DOWNLOAD_LINK.matcher(html);
        while (link.find()) {
            if (!tag.equals(link.group(2))) continue;
            int end = html.indexOf("</li>", link.end());
            Matcher digest = DIGEST.matcher(html.substring(link.end(), end < 0 ? html.length() : end));
            if (!digest.find()) continue;
            assets.put(new JSONObject().put("name", link.group(3)).put("state", "uploaded")
                    .put("digest", digest.group()).put("size", 0)
                    .put("browser_download_url", "https://github.com" + link.group(1)));
        }
        return assets;
    }

    static String read(String url, String accept) throws IOException {
        HttpURLConnection request = open(url, accept);
        try {
            int status = request.getResponseCode();
            if (status != 200) throw new IOException("GitHub 返回 HTTP " + status);
            try (InputStream stream = request.getInputStream()) {
                ByteArrayOutputStream content = new ByteArrayOutputStream();
                byte[] buffer = new byte[8192];
                for (int count; (count = stream.read(buffer)) != -1;) {
                    if (content.size() + count > 512 * 1024) throw new IOException("发布信息超出长度限制");
                    content.write(buffer, 0, count);
                }
                return content.toString("UTF-8");
            }
        } finally {
            request.disconnect();
        }
    }

    static JSONObject fallback(boolean lab) throws IOException, JSONException {
        String tag = null;
        if (lab) {
            tag = atomTag(read(ATOM, "application/atom+xml"), true);
        } else {
            try {
                tag = tagFromUrl(location(LATEST));
            } catch (IOException unavailable) {
                tag = null;
            }
            if (tag == null) tag = atomTag(read(ATOM, "application/atom+xml"), false);
        }
        if (tag == null) throw new IOException("GitHub 发布页没有可用的版本");
        JSONObject release = new JSONObject().put("tag_name", tag).put("prerelease", lab).put("draft", false)
                .put("assets", webAssets(tag, read(EXPANDED + tag, "text/html")));
        JSONArray assets = release.getJSONArray("assets");
        for (int i = 0; i < assets.length(); i++) {
            JSONObject asset = assets.getJSONObject(i);
            if (asset.getString("name").endsWith(".apk"))
                asset.put("size", size(asset.getString("browser_download_url")));
        }
        parse(release, lab);
        return release;
    }

    private static HttpURLConnection open(String url, String accept) throws IOException {
        HttpURLConnection request = (HttpURLConnection) new URL(url).openConnection();
        request.setUseCaches(false);
        request.setConnectTimeout(12000);
        request.setReadTimeout(15000);
        request.setInstanceFollowRedirects(false);
        request.setRequestProperty("Accept", accept);
        request.setRequestProperty("Accept-Encoding", "identity");
        request.setRequestProperty("User-Agent", "Ji-Yi-Xia-Android");
        return request;
    }

    private static String location(String url) throws IOException {
        HttpURLConnection request = open(url, "text/html");
        try {
            int status = request.getResponseCode();
            String location = request.getHeaderField("Location");
            if (status < 300 || status > 399 || location == null) throw new IOException("GitHub 发布页没有跳转");
            return location;
        } finally {
            request.disconnect();
        }
    }

    private static long size(String url) throws IOException {
        String next = url;
        for (int hop = 0; hop < 6; hop++) {
            HttpURLConnection request = open(next, "*/*");
            try {
                request.setRequestMethod("HEAD");
                int status = request.getResponseCode();
                if (status == 200) {
                    long length = request.getContentLengthLong();
                    if (length <= 0) throw new IOException("GitHub 安装包大小无效");
                    return length;
                }
                if (status < 300 || status > 399) throw new IOException("GitHub 返回 HTTP " + status);
                next = request.getHeaderField("Location");
                if (next == null || !allowed(next)) throw new IOException("GitHub 下载地址异常");
            } finally {
                request.disconnect();
            }
        }
        throw new IOException("GitHub 跳转次数过多");
    }

    private static boolean allowed(String url) {
        try {
            URI uri = new URI(url);
            String host = uri.getHost();
            return "https".equals(uri.getScheme()) && host != null
                    && ("github.com".equals(host) || host.endsWith(".githubusercontent.com"));
        } catch (Exception error) {
            return false;
        }
    }
}
