package kr.kimho.ai;

import android.util.Base64;
import org.json.*;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.security.*;
import java.security.cert.*;
import javax.net.ssl.*;
import java.util.Locale;
import java.util.UUID;

final class Api {
    private final Vault vault;
    Api(Vault v) { vault=v; }
    static String hex(byte[] bytes) { StringBuilder b=new StringBuilder(); for(byte x:bytes) b.append(String.format(Locale.ROOT,"%02x", x&255)); return b.toString(); }
    private static byte[] hash(byte[] b) throws Exception { return MessageDigest.getInstance("SHA-256").digest(b); }
    static URL localUrl(String value) throws Exception {
        URL u=new URI(value.trim()).toURL();
        if(!"http".equals(u.getProtocol()) || !"127.0.0.1".equals(u.getHost()) || u.getPort()<1 || u.getUserInfo()!=null || u.getQuery()!=null || u.getRef()!=null || !(u.getPath().isEmpty()||"/".equals(u.getPath()))) throw new IllegalArgumentException("로컬 주소는 http://127.0.0.1:포트 형식만 지원합니다.");
        return u;
    }
    static URL pcUrl(String value) throws Exception {
        URL u=new URI(value.trim()).toURL();
        if(!"https".equals(u.getProtocol()) || u.getHost().isEmpty() || u.getUserInfo()!=null || u.getQuery()!=null || u.getRef()!=null || !(u.getPath().isEmpty()||"/".equals(u.getPath()))) throw new IllegalArgumentException("PC 주소는 HTTPS 서버 주소만 지원합니다.");
        return u;
    }
    static String normalizePin(String pin) {
        String p=pin.replace(":","").replace(" ","").toLowerCase(Locale.ROOT);
        if(!p.matches("[0-9a-f]{64}")) throw new IllegalArgumentException("인증서 SHA-256 값 64자리를 입력하세요.");
        return p;
    }
    private static URL route(URL base,String path) throws Exception { return new URL(base.getProtocol(),base.getHost(),base.getPort(),path); }
    private HttpsURLConnection pinned(URL url,String rawPin) throws Exception {
        String pin=normalizePin(rawPin);
        X509TrustManager trust=new X509TrustManager(){
            public X509Certificate[] getAcceptedIssuers(){return new X509Certificate[0];}
            public void checkClientTrusted(X509Certificate[] c,String a)throws CertificateException{throw new CertificateException("client");}
            public void checkServerTrusted(X509Certificate[] chain,String a)throws CertificateException{
                try{
                    if(chain==null||chain.length==0) throw new CertificateException("no certificate");
                    chain[0].checkValidity();
                    if(!MessageDigest.isEqual(hash(chain[0].getEncoded()),hexDecode(pin)))throw new CertificateException("PC 인증서 불일치");
                }catch(Exception e){throw new CertificateException(e);}
            }
        };
        SSLContext ssl=SSLContext.getInstance("TLS"); ssl.init(null,new TrustManager[]{trust},new SecureRandom());
        HttpsURLConnection c=(HttpsURLConnection)url.openConnection(); c.setSSLSocketFactory(ssl.getSocketFactory());
        // Keep default hostname verification: PC certificate must include its DNS/IP SAN.
        return c;
    }
    private static byte[] hexDecode(String h){byte[] b=new byte[h.length()/2];for(int i=0;i<b.length;i++)b[i]=(byte)Integer.parseInt(h.substring(2*i,2*i+2),16);return b;}
    private HttpURLConnection open(URL url,String method,byte[] body,String pin) throws Exception {
        HttpURLConnection c=pin==null?(HttpURLConnection)url.openConnection():pinned(url,pin);
        c.setInstanceFollowRedirects(false); c.setConnectTimeout(8000); c.setReadTimeout(150000);
        c.setRequestMethod(method); c.setRequestProperty("Accept","application/json, video/mp4");
        if(pin!=null){
            String ts=Long.toString(System.currentTimeMillis()/1000), nonce=UUID.randomUUID().toString();
            String signed=method+"\n"+url.getPath()+"\n"+ts+"\n"+nonce+"\n"+hex(hash(body));
            c.setRequestProperty("X-Kimho-Time",ts);c.setRequestProperty("X-Kimho-Nonce",nonce);
            c.setRequestProperty("X-Kimho-Signature",vault.sign(signed.getBytes(StandardCharsets.UTF_8)));
        }
        if("POST".equals(method)){c.setDoOutput(true);c.setRequestProperty("Content-Type","application/json");c.setFixedLengthStreamingMode(body.length);
            try(OutputStream out=c.getOutputStream()){out.write(body);}}
        return c;
    }
    private byte[] request(URL url,String method,JSONObject data,String pin,int cap) throws Exception {
        byte[] body=data==null?new byte[0]:data.toString().getBytes(StandardCharsets.UTF_8);
        HttpURLConnection c=open(url,method,body,pin);
        try{
            int code=c.getResponseCode(); if(code<200||code>=300)throw new IOException("HTTP "+code+" ("+url.getPath()+")");
            try(InputStream in=c.getInputStream();ByteArrayOutputStream out=new ByteArrayOutputStream()){
                byte[] buf=new byte[8192];int n,total=0;
                while((n=in.read(buf))!=-1){total+=n;if(total>cap)throw new IOException("응답 용량 초과");out.write(buf,0,n);}
                return out.toByteArray();
            }
        }finally{c.disconnect();}
    }
    private JSONObject json(URL url,String method,JSONObject body,String pin)throws Exception{
        return new JSONObject(new String(request(url,method,body,pin,1024*1024),StandardCharsets.UTF_8));
    }
    String chat(boolean pc,String base,String pin,JSONArray messages)throws Exception{
        JSONObject body=new JSONObject().put("messages",messages).put("max_tokens",512).put("temperature",0.7).put("stream",false);
        JSONObject reply;
        if(pc){reply=json(route(pcUrl(base),"/v1/chat"),"POST",body,pin);}
        else{body.put("model","local");reply=json(route(localUrl(base),"/v1/chat/completions"),"POST",body,null);}
        String result=reply.getJSONArray("choices").getJSONObject(0).getJSONObject("message").getString("content");
        if(result.trim().isEmpty())throw new IOException("AI 응답이 비어 있습니다.");return result;
    }
    JSONObject pcStatus(String base,String pin)throws Exception{return json(route(pcUrl(base),"/v1/status"),"GET",null,pin);}
    JSONObject createVideo(String base,String pin,int seconds)throws Exception{return json(route(pcUrl(base),"/v1/render"),"POST",new JSONObject().put("seconds",seconds),pin);}
    JSONObject videoStatus(String base,String pin,String id)throws Exception{return json(route(pcUrl(base),"/v1/render/"+safeId(id)),"GET",null,pin);}
    byte[] video(String base,String pin,String id)throws Exception{return request(route(pcUrl(base),"/v1/video/"+safeId(id)),"GET",null,pin,16*1024*1024);}
    private String safeId(String id){if(!id.matches("[0-9a-f]{32}"))throw new IllegalArgumentException("작업 ID 오류");return id;}
}
