package kr.kimho.ai;

import java.io.*;
import java.net.URL;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.security.MessageDigest;
import javax.net.ssl.HttpsURLConnection;
import java.util.Locale;

/** Downloads a public, pinned model into app-private storage; no user text is sent. */
public final class ModelStore {
    static final long SIZE=613722264L;
    static final String SHA256="c5f39b4191926786c3e6668b62af4d6eb15248dfc7a5348252a9b406f33f2108";
    static final String URL_STRING="https://huggingface.co/litert-community/Qwen3-0.6B/resolve/e6687177e00897731e7716267eebd4eba0dde7c2/Qwen3-0.6B.litertlm";
    private final File target,partial;
    interface Progress { void update(long received,long total); }
    ModelStore(File directory) {
        target=new File(directory,"qwen3-06b-e668717.litertlm");
        partial=new File(directory,target.getName()+".part");
    }
    File model(){return target;}
    boolean available(){return target.isFile()&&target.length()==SIZE;}
    long partialBytes(){return partial.isFile()?Math.min(SIZE,partial.length()):0;}
    static String digest(File file) throws Exception {
        MessageDigest sha=MessageDigest.getInstance("SHA-256");
        try(InputStream in=new BufferedInputStream(new FileInputStream(file))){
            byte[] buffer=new byte[256*1024];int n;
            while((n=in.read(buffer))!=-1){ if(Thread.currentThread().isInterrupted())throw new InterruptedIOException();sha.update(buffer,0,n); }
        }
        StringBuilder out=new StringBuilder();
        for(byte b:sha.digest())out.append(String.format(Locale.ROOT,"%02x",b&255));
        return out.toString();
    }
    static boolean matches(File file,long expectedSize,String expectedSha)throws Exception{
        return file.isFile()&&file.length()==expectedSize&&MessageDigest.isEqual(
            digest(file).getBytes(java.nio.charset.StandardCharsets.US_ASCII),
            expectedSha.getBytes(java.nio.charset.StandardCharsets.US_ASCII));
    }
    boolean verified()throws Exception{return matches(target,SIZE,SHA256);}
    static boolean allowed(URL url){
        String host=url.getHost().toLowerCase(Locale.ROOT);
        return "https".equals(url.getProtocol())&&url.getUserInfo()==null&&
            (url.getPort()==-1||url.getPort()==443)&&
            (host.equals("huggingface.co")||host.endsWith(".huggingface.co")||host.equals("hf.co")||host.endsWith(".hf.co"));
    }
    static boolean validRange(String range,long offset,long size){
        if(range==null)return false;
        return range.equals("bytes "+offset+"-"+(size-1)+"/"+size);
    }
    private static HttpsURLConnection connect(long offset)throws IOException{
        URL url=new URL(URL_STRING);
        for(int i=0;i<8;i++){
            if(!allowed(url))throw new IOException("허용되지 않은 모델 다운로드 주소");
            HttpsURLConnection c=(HttpsURLConnection)url.openConnection();
            c.setInstanceFollowRedirects(false);c.setConnectTimeout(15000);c.setReadTimeout(35000);
            c.setRequestProperty("Accept-Encoding","identity");
            c.setRequestProperty("User-Agent","KimhoAI-Local/0.2");
            if(offset>0)c.setRequestProperty("Range","bytes="+offset+"-");
            int status=c.getResponseCode();
            if(status==301||status==302||status==303||status==307||status==308){
                String location=c.getHeaderField("Location");c.disconnect();
                if(location==null)throw new IOException("모델 다운로드 리디렉션 오류");
                url=new URL(url,location);continue;
            }
            return c;
        }
        throw new IOException("모델 다운로드 리디렉션 초과");
    }
    // All activities in the same process share this lock; restarting resumes the same partial file.
    private static final Object LOCK=new Object();
    File prepare(Progress callback)throws Exception{
        synchronized(LOCK){
            if(verified()){callback.update(SIZE,SIZE);return target;}
            if(target.exists()&&!target.delete())throw new IOException("손상된 모델을 정리하지 못했습니다.");
            long offset=partial.exists()?partial.length():0;
            if(offset>SIZE){if(!partial.delete())throw new IOException("임시 파일 정리 실패");offset=0;}
            if(offset==SIZE){
                if(matches(partial,SIZE,SHA256)){Files.move(partial.toPath(),target.toPath(),StandardCopyOption.ATOMIC_MOVE);callback.update(SIZE,SIZE);return target;}
                if(!partial.delete())throw new IOException("임시 모델 검증 실패");offset=0;
            }
            if(target.getParentFile().getUsableSpace()<SIZE-offset+128L*1024*1024)throw new IOException("저장 공간이 부족합니다. 1GB 이상 여유 공간을 확보하세요.");
            HttpsURLConnection c=connect(offset);
            try{
                int status=c.getResponseCode();
                if(status==200){offset=0;}
                else if(status!=206||offset==0||!validRange(c.getHeaderField("Content-Range"),offset,SIZE))
                    throw new IOException("모델 다운로드 HTTP "+status+" 또는 범위 불일치");
                long expected=SIZE-offset, declared=c.getContentLengthLong();
                if(declared!=-1&&declared!=expected)throw new IOException("모델 다운로드 크기 불일치");
                callback.update(offset,SIZE);
                try(InputStream in=new BufferedInputStream(c.getInputStream());FileOutputStream out=new FileOutputStream(partial,offset>0)){
                    byte[] buffer=new byte[256*1024];int n;long count=offset,last=offset;
                    while((n=in.read(buffer))!=-1){
                        if(Thread.currentThread().isInterrupted())throw new InterruptedIOException("다운로드 중단");
                        if(count+n>SIZE)throw new IOException("모델 다운로드 크기 초과");
                        out.write(buffer,0,n);count+=n;
                        if(count-last>=4L*1024*1024||count==SIZE){callback.update(count,SIZE);last=count;}
                    }
                    out.getFD().sync();
                    if(count!=SIZE)throw new IOException("다운로드 중단. 다시 누르면 이어받습니다.");
                }
            } finally{c.disconnect();}
            if(!matches(partial,SIZE,SHA256)){
                partial.delete();throw new IOException("모델 SHA-256 검증 실패. 다시 다운로드하세요.");
            }
            Files.move(partial.toPath(),target.toPath(),StandardCopyOption.ATOMIC_MOVE);
            callback.update(SIZE,SIZE);return target;
        }
    }
}
