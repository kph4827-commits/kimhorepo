package kr.kimho.ai;
import java.io.File;
import java.net.URL;
import java.nio.file.Files;
public final class ModelStoreTest {
    static void check(boolean condition) { if(!condition)throw new AssertionError(); }
    public static void main(String[] args)throws Exception {
        File f=File.createTempFile("kimho-model-test",".tmp");
        try{
            Files.write(f.toPath(),new byte[]{97,98,99});
            check(ModelStore.matches(f,3,"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"));
            check(!ModelStore.matches(f,4,"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"));
            check(!ModelStore.matches(f,3,"0000000000000000000000000000000000000000000000000000000000000000"));
            check(ModelStore.allowed(new URL("https://huggingface.co/x")));
            check(ModelStore.allowed(new URL("https://cas-bridge.xethub.hf.co/x")));
            check(!ModelStore.allowed(new URL("http://huggingface.co/x")));
            check(!ModelStore.allowed(new URL("https://huggingface.co.evil.example/x")));
            check(!ModelStore.allowed(new URL("https://user@huggingface.co/x")));
            check(ModelStore.validRange("bytes 10-99/100",10,100));
            check(!ModelStore.validRange("bytes 9-99/100",10,100));
            check(!ModelStore.validRange("bytes 10-98/100",10,100));
            System.out.println("11 ModelStore checks passed");
        } finally { f.delete(); }
    }
}
