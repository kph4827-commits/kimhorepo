package kr.kimho.ai;

import android.content.Context;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import org.json.JSONArray;
import java.nio.charset.StandardCharsets;
import java.security.KeyPairGenerator;
import java.security.KeyStore;
import java.security.Signature;
import java.security.spec.ECGenParameterSpec;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

final class Vault {
    private static final String AES = "kimho.history.v1", EC = "kimho.device.v1";
    private final Context ctx;
    Vault(Context ctx) { this.ctx = ctx; }
    private KeyStore ks() throws Exception { KeyStore k=KeyStore.getInstance("AndroidKeyStore"); k.load(null); return k; }
    private synchronized SecretKey aes() throws Exception {
        KeyStore k=ks();
        if (!k.containsAlias(AES)) {
            KeyGenerator g=KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES,"AndroidKeyStore");
            g.init(new KeyGenParameterSpec.Builder(AES,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256).build()); g.generateKey();
        }
        return (SecretKey)ks().getKey(AES,null);
    }
    private synchronized KeyStore ec() throws Exception {
        KeyStore k=ks();
        if (!k.containsAlias(EC)) {
            KeyPairGenerator g=KeyPairGenerator.getInstance(KeyProperties.KEY_ALGORITHM_EC,"AndroidKeyStore");
            g.initialize(new KeyGenParameterSpec.Builder(EC,KeyProperties.PURPOSE_SIGN|KeyProperties.PURPOSE_VERIFY)
                .setAlgorithmParameterSpec(new ECGenParameterSpec("secp256r1"))
                .setDigests(KeyProperties.DIGEST_SHA256).build()); g.generateKeyPair();
        }
        return ks();
    }
    String publicKey() throws Exception { return Base64.encodeToString(ec().getCertificate(EC).getPublicKey().getEncoded(),Base64.NO_WRAP); }
    String sign(byte[] message) throws Exception {
        Signature s=Signature.getInstance("SHA256withECDSA");
        s.initSign((java.security.PrivateKey)ec().getKey(EC,null)); s.update(message);
        return Base64.encodeToString(s.sign(), Base64.NO_WRAP);
    }
    void save(JSONArray history) throws Exception {
        Cipher c=Cipher.getInstance("AES/GCM/NoPadding"); c.init(Cipher.ENCRYPT_MODE,aes());
        byte[] cipher=c.doFinal(history.toString().getBytes(StandardCharsets.UTF_8));
        String record=Base64.encodeToString(c.getIV(),Base64.NO_WRAP)+":"+Base64.encodeToString(cipher,Base64.NO_WRAP);
        if (!ctx.getSharedPreferences("vault",0).edit().putString("history",record).commit()) throw new java.io.IOException("저장 실패");
    }
    JSONArray load() throws Exception {
        String record=ctx.getSharedPreferences("vault",0).getString("history",null);
        if(record==null) return new JSONArray();
        String[] parts=record.split(":",2); if(parts.length!=2) throw new IllegalStateException("대화 데이터 오류");
        Cipher c=Cipher.getInstance("AES/GCM/NoPadding"); c.init(Cipher.DECRYPT_MODE,aes(),new GCMParameterSpec(128,Base64.decode(parts[0],Base64.NO_WRAP)));
        return new JSONArray(new String(c.doFinal(Base64.decode(parts[1],Base64.NO_WRAP)),StandardCharsets.UTF_8));
    }
}
