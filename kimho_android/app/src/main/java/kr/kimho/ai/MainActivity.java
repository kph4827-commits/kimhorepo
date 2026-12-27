package kr.kimho.ai;

import android.app.*;
import android.os.*;
import android.content.*;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.hardware.biometrics.BiometricManager;
import android.hardware.biometrics.BiometricPrompt;
import android.view.*;
import android.widget.*;
import org.json.*;
import java.io.*;
import java.util.concurrent.*;

public final class MainActivity extends Activity {
    private static final int BG=0xFFF4F8F7, INK=0xFF153B40, MUTED=0xFF5A7374, ACCENT=0xFF006C65;
    private LinearLayout root, content; private String page="chat", notice="";
    private boolean unlocked=false,authInFlight=false,busy=false,pcMode=false,historyOk=false;
    private Vault vault; private Api api; private JSONArray history=new JSONArray();
    private SharedPreferences prefs; private final ExecutorService worker=Executors.newSingleThreadExecutor();
    private VideoView activePlayer; private File videoFile; private String jobId=""; private EditText draft; private String draftText="";
    @Override public void onCreate(Bundle b){
        super.onCreate(b);getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        prefs=getSharedPreferences("settings",MODE_PRIVATE);vault=new Vault(this);api=new Api(vault);
        pcMode=prefs.getBoolean("pcMode",false);jobId=prefs.getString("jobId","");
        videoFile=new File(getFilesDir(),"last-preview.mp4");
        lockScreen("휴대폰 인증 후 사용하세요.");
    }
    @Override protected void onStart(){super.onStart();if(!unlocked&&!authInFlight) authenticate();}
    @Override protected void onStop(){super.onStop();if(activePlayer!=null){activePlayer.stopPlayback();activePlayer=null;}unlocked=false;lockScreen("보호된 Kimho AI");}
    @Override protected void onDestroy(){worker.shutdownNow();super.onDestroy();}
    private int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    private GradientDrawable bg(int color,int radius){GradientDrawable d=new GradientDrawable();d.setColor(color);d.setCornerRadius(dp(radius));return d;}
    private TextView label(String value,int size,int color,boolean bold){
        TextView t=new TextView(this);t.setText(value);t.setTextSize(size);t.setTextColor(color);
        if(bold)t.setTypeface(Typeface.DEFAULT,Typeface.BOLD); t.setPadding(0,dp(3),0,dp(3));return t;
    }
    private LinearLayout column(){LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.VERTICAL);return l;}
    private LinearLayout row(){LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.HORIZONTAL);l.setGravity(Gravity.CENTER_VERTICAL);return l;}
    private void gap(LinearLayout l,int h){View v=new View(this);l.addView(v,new LinearLayout.LayoutParams(1,dp(h)));}
    private Button button(String title,boolean primary,Runnable action){
        Button b=new Button(this);b.setAllCaps(false);b.setText(title);b.setTextSize(14);b.setTextColor(primary?Color.WHITE:ACCENT);
        b.setBackground(bg(primary?ACCENT:0xFFE1F0ED,12));b.setMinHeight(dp(44));b.setPadding(dp(12),dp(8),dp(12),dp(8));
        b.setOnClickListener(v->action.run());return b;
    }
    private void weighted(LinearLayout row,View v){LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,dp(48),1);lp.setMargins(dp(3),0,dp(3),0);row.addView(v,lp);}
    private EditText field(String text,String hint){
        EditText e=new EditText(this);e.setText(text);e.setHint(hint);e.setTextSize(15);e.setTextColor(INK);e.setHintTextColor(MUTED);
        e.setPadding(dp(12),dp(12),dp(12),dp(12));e.setBackground(bg(Color.WHITE,12));return e;
    }
    private void shell(){
        root=column();root.setBackgroundColor(BG);root.setOnApplyWindowInsetsListener((v,insets)->{
            android.graphics.Insets bar=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.ime());
            v.setPadding(dp(18)+bar.left,dp(14)+bar.top,dp(18)+bar.right,dp(14)+bar.bottom);return insets;
        });
        setContentView(root);root.requestApplyInsets();
    }
    private void lockScreen(String msg){
        shell();root.setGravity(Gravity.CENTER);root.addView(label("Kimho AI",32,INK,true));gap(root,10);root.addView(label(msg,16,MUTED,false));
        gap(root,24);root.addView(button("기기 인증",true,this::authenticate));
    }
    private void authenticate(){
        if(authInFlight||unlocked)return;
        KeyguardManager k=(KeyguardManager)getSystemService(KEYGUARD_SERVICE);
        if(!k.isDeviceSecure()){lockScreen("설정에서 화면 잠금 PIN 또는 지문을 등록하세요.");return;}
        authInFlight=true;
        try{
            BiometricPrompt p=new BiometricPrompt.Builder(this).setTitle("Kimho AI 개인 인증")
                .setSubtitle("등록된 지문 또는 기기 잠금으로 확인")
                .setAllowedAuthenticators(BiometricManager.Authenticators.BIOMETRIC_STRONG|BiometricManager.Authenticators.DEVICE_CREDENTIAL).build();
            p.authenticate(new CancellationSignal(),getMainExecutor(),new BiometricPrompt.AuthenticationCallback(){
                @Override public void onAuthenticationSucceeded(BiometricPrompt.AuthenticationResult r){authInFlight=false;unlocked=true;
                    try{history=vault.load();historyOk=true;}catch(Exception e){historyOk=false;notice="대화 복호화 실패: 기존 데이터 보존 중";}render();}
                @Override public void onAuthenticationError(int code,CharSequence why){authInFlight=false;unlocked=false;lockScreen(why.toString());}
            });
        }catch(Exception e){authInFlight=false;lockScreen("인증을 시작할 수 없습니다.");}
    }
    private void rememberDraft(){if(draft!=null){draftText=draft.getText().toString();draft=null;}}
    private void navigate(String p){rememberDraft();page=p;render();}
    private void render(){
        if(!unlocked)return;if(activePlayer!=null){activePlayer.stopPlayback();activePlayer=null;}rememberDraft();shell();
        LinearLayout top=row();LinearLayout brand=column();brand.addView(label("Kimho AI",26,INK,true));brand.addView(label("개인 AI 워크스페이스",12,MUTED,false));
        top.addView(brand,new LinearLayout.LayoutParams(0,-2,1));TextView mode=label(pcMode?"PC 연결 모드":"기기 로컬 모드",12,ACCENT,true);top.addView(mode);root.addView(top);
        gap(root,14);LinearLayout tabs=row();weighted(tabs,button("대화","chat".equals(page),()->navigate("chat")));weighted(tabs,button("영상","video".equals(page),()->navigate("video")));weighted(tabs,button("설정","settings".equals(page),()->navigate("settings")));root.addView(tabs);
        if(!notice.isEmpty()){gap(root,8);root.addView(label(notice,13,MUTED,false));}
        gap(root,12);content=column();root.addView(content,new LinearLayout.LayoutParams(-1,0,1));
        if("chat".equals(page))showChat();else if("video".equals(page))showVideo();else showSettings();
    }
    private void showChat(){
        ScrollView sc=new ScrollView(this);LinearLayout list=column();sc.addView(list);content.addView(sc,new LinearLayout.LayoutParams(-1,0,1));
        if(history.length()==0){gap(list,30);list.addView(label("무엇을 도와드릴까요?",25,INK,true));list.addView(label("한국어로 질문하거나 이야기를 구상하세요. 로컬 AI는 휴대폰의 llama-server가 필요합니다.",15,MUTED,false));}
        for(int i=0;i<history.length();i++){
            JSONObject m=history.optJSONObject(i);if(m==null)continue;boolean user="user".equals(m.optString("role"));
            LinearLayout bubble=column();bubble.setBackground(bg(user?0xFFD8EDE7:Color.WHITE,16));bubble.setPadding(dp(13),dp(9),dp(13),dp(9));
            bubble.addView(label(user?"나":"Kimho AI",12,ACCENT,true));TextView txt=label(m.optString("content"),16,INK,false);txt.setTextIsSelectable(true);bubble.addView(txt);
            LinearLayout.LayoutParams bp=new LinearLayout.LayoutParams(-1,-2);bp.setMargins(user?dp(32):0,0,user?0:dp(20),dp(9));list.addView(bubble,bp);
        }
        sc.post(()->sc.fullScroll(View.FOCUS_DOWN));gap(content,10);
        draft=field(draftText,"질문을 입력하세요");draft.setMaxLines(4);content.addView(draft);
        gap(content,7);Button send=button(busy?"처리 중…":"메시지 전송",true,this::send);send.setEnabled(!busy&&historyOk);content.addView(send);
    }
    private void append(String role,String value)throws JSONException{
        history.put(new JSONObject().put("role",role).put("content",value));
        while(history.length()>60)history.remove(0);
    }
    private void send(){
        if(busy||!historyOk||draft==null)return;
        String prompt=draft.getText().toString().trim();if(prompt.isEmpty())return;
        if(prompt.length()>4000){notice="한 번에 4,000자까지 입력할 수 있습니다.";render();return;}
        try{
            append("user",prompt);vault.save(history);
            JSONArray messages=new JSONArray().put(new JSONObject().put("role","system").put("content","당신은 한국어 개인 도우미 Kimho AI입니다. 모르는 사실은 모른다고 답하세요."));
            for(int i=Math.max(0,history.length()-12);i<history.length();i++)messages.put(history.getJSONObject(i));
            draft.setText("");draftText="";
            boolean usePc=pcMode;String base=usePc?pcBase():localBase(),pin=pin();
            runTask("AI 응답 생성 중",()->api.chat(usePc,base,pin,messages),result->{append("assistant",result);vault.save(history);notice="응답 저장 완료";});
        }catch(Exception e){notice="저장 오류: "+safeError(e);render();}
    }
    private String pcBase(){return prefs.getString("pcBase","");}
    private String localBase(){return prefs.getString("localBase","http://127.0.0.1:8080");}
    private String pin(){return prefs.getString("pin","");}
    private void showSettings(){
        ScrollView sc=new ScrollView(this);LinearLayout form=column();sc.addView(form);content.addView(sc);
        form.addView(label("AI 실행 방식",20,INK,true));LinearLayout modes=row();
        weighted(modes,button("로컬 AI",!pcMode,()->{pcMode=false;prefs.edit().putBoolean("pcMode",false).apply();notice="로컬 모델 서버 사용";render();}));
        weighted(modes,button("PC AI",pcMode,()->{pcMode=true;prefs.edit().putBoolean("pcMode",true).apply();notice="PC 연결 모드";render();}));form.addView(modes);gap(form,14);
        form.addView(label("휴대폰 llama-server",15,INK,true));EditText local=field(localBase(),"http://127.0.0.1:8080");local.setSingleLine();form.addView(local);gap(form,12);
        form.addView(label("PC 브리지 HTTPS 주소",15,INK,true));EditText pc=field(pcBase(),"https://192.168.0.10:8443");pc.setSingleLine();form.addView(pc);gap(form,12);
        form.addView(label("PC 인증서 SHA-256 지문",15,INK,true));EditText fingerprint=field(pin(),"64자리 16진수 지문");form.addView(fingerprint);gap(form,12);
        form.addView(button("연결 정보 저장",true,()->{
            try{String l=local.getText().toString().trim(),p=pc.getText().toString().trim(),f=fingerprint.getText().toString().trim();Api.localUrl(l);
                if(!p.isEmpty()||!f.isEmpty()){Api.pcUrl(p);f=Api.normalizePin(f);}
                prefs.edit().putString("localBase",l).putString("pcBase",p).putString("pin",f).apply();notice="설정 저장 완료";render();}
            catch(Exception e){notice=safeError(e);render();}
        }));gap(form,12);
        form.addView(button("기기 공개키 복사 (PC 등록용)",false,()->{
            try{ClipboardManager c=(ClipboardManager)getSystemService(CLIPBOARD_SERVICE);c.setPrimaryClip(ClipData.newPlainText("Kimho device public key",vault.publicKey()));
                notice="공개키를 복사했습니다. PC에 등록하세요.";render();}
            catch(Exception e){notice=safeError(e);render();}
        }));gap(form,10);Button connect=button("PC 연결 확인",false,()->runTask("PC 연결 확인 중",()->api.pcStatus(pcBase(),pin()).toString(),r->notice=r));connect.setEnabled(!busy);form.addView(connect);gap(form,14);
        form.addView(button("대화 기록 모두 삭제",false,()->new AlertDialog.Builder(this).setTitle("대화 기록 삭제").setMessage("이 기기의 대화 기록을 지울까요?")
            .setNegativeButton("취소",null).setPositiveButton("삭제",(d,w)->{if(busy)return;try{vault.save(new JSONArray());history=new JSONArray();historyOk=true;notice="대화 기록 삭제 완료";render();}catch(Exception e){notice=safeError(e);render();}}).show()));
        gap(form,16);form.addView(label("비밀키와 대화 기록은 GitHub로 전송하지 않습니다. PC 모드를 선택하면 대화는 등록된 PC로 전송됩니다.",13,MUTED,false));
    }
    private void showVideo(){
        ScrollView sc=new ScrollView(this);LinearLayout form=column();sc.addView(form);content.addView(sc);
        form.addView(label("격투 영상 제작",23,INK,true));form.addView(label("PC의 kimhorepo 기존 듀얼 엔진으로 미리보기 MP4를 생성합니다.",15,MUTED,false));gap(form,16);
        LinearLayout durations=row();for(int seconds:new int[]{2,4,8}){Button b=button(seconds+"초",true,()->startVideo(seconds));b.setEnabled(!busy);weighted(durations,b);}form.addView(durations);gap(form,10);
        if(!jobId.isEmpty()){form.addView(label("최근 작업: "+jobId.substring(0,8),13,MUTED,false));Button b=button("최근 작업 확인 / 내려받기",false,this::resumeVideo);b.setEnabled(!busy);form.addView(b);}
        if(videoFile.isFile()){
            gap(form,16);VideoView player=new VideoView(this);activePlayer=player;player.setVideoPath(videoFile.getAbsolutePath());MediaController controls=new MediaController(this);controls.setAnchorView(player);player.setMediaController(controls);
            form.addView(player,new LinearLayout.LayoutParams(-1,dp(230)));form.addView(button("저장된 영상 재생",true,()->{player.start();}));form.addView(button("저장 영상 삭제",false,()->{if(videoFile.delete()){notice="영상 삭제 완료";render();}}));
        }
    }
    private void startVideo(int seconds){
        String base=pcBase(),finger=pin();
        runTask("PC 영상 생성 요청 중",()->{
            String id=api.createVideo(base,finger,seconds).getString("id");prefs.edit().putString("jobId",id).commit();return id;
        },id->{jobId=id;notice="PC 작업 등록 완료. 최근 작업 확인으로 다운로드하세요.";});
    }
    private void resumeVideo(){
        String base=pcBase(),finger=pin(),id=jobId;
        runTask("PC 작업 확인 중",()->{
            JSONObject r=api.videoStatus(base,finger,id);String state=r.getString("state");
            if(!"done".equals(state))return "PC 작업 상태: "+state;
            byte[] bytes=api.video(base,finger,id);File temp=new File(getFilesDir(),"preview.tmp");
            try(FileOutputStream f=new FileOutputStream(temp)){f.write(bytes);}
            if(!temp.renameTo(videoFile)){temp.delete();throw new IOException("영상 저장 실패");}
            return "영상 저장 완료 · "+bytes.length/1024+" KB";
        },r->notice=r);
    }
    interface Work {String execute() throws Exception;}
    interface Done {void accept(String result) throws Exception;}
    private void runTask(String status,Work job,Done done){
        if(busy)return;busy=true;notice=status;render();
        worker.execute(()->{
            try{String result=job.execute();runOnUiThread(()->{if(isDestroyed())return;busy=false;try{done.accept(result);}catch(Exception e){notice=safeError(e);}if(unlocked)render();});}
            catch(Exception e){String err=safeError(e);runOnUiThread(()->{if(isDestroyed())return;busy=false;notice="처리 실패: "+err;if(unlocked)render();});}
        });
    }
    private static String safeError(Exception e){String m=e.getMessage();return m==null?e.getClass().getSimpleName():m;}
}
