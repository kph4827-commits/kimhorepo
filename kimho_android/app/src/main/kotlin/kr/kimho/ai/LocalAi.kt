package kr.kimho.ai

import com.google.ai.edge.litertlm.Backend
import com.google.ai.edge.litertlm.Contents
import com.google.ai.edge.litertlm.ConversationConfig
import com.google.ai.edge.litertlm.Engine
import com.google.ai.edge.litertlm.EngineConfig
import com.google.ai.edge.litertlm.Message
import org.json.JSONArray
import java.io.File

/** Owned by the Activity's single background executor; never calls a network API. */
class LocalAi(private val store: ModelStore, private val cacheDir: File) {
    private var engine: Engine? = null

    @Throws(Exception::class)
    fun answer(messages: JSONArray): String {
        require(messages.length() > 0)
        val current = messages.getJSONObject(messages.length() - 1).getString("content")
        // Keep a short context for the 8GB Galaxy S24. The full encrypted history stays in the app.
        require(current.length <= 1000) { "휴대폰 AI는 한 번에 1,000자 이내로 질문하세요." }
        val runtime = engine ?: run {
            check(store.verified()) { "모델이 손상되었거나 아직 준비되지 않았습니다. 모델을 다시 받으세요." }
            val created = Engine(EngineConfig(
                modelPath = store.model().absolutePath,
                backend = Backend.CPU(),
                cacheDir = cacheDir.absolutePath,
                maxNumTokens = 2048,
            ))
            created.initialize()
            engine = created
            created
        }
        val prior = mutableListOf<Message>()
        // Keep at most one complete recent prior turn. Avoid duplicated or orphaned messages.
        val end = messages.length() - 1
        if (end >= 3) {
            val a = messages.optJSONObject(end - 2)
            val b = messages.optJSONObject(end - 1)
            if (a?.optString("role") == "user" && b?.optString("role") == "assistant") {
                prior.add(Message.user(a.optString("content").take(400)))
                prior.add(Message.model(b.optString("content").take(400)))
            }
        }
        val config = ConversationConfig(
            systemInstruction = Contents.of("당신은 한국어로 답하는 개인 비서 Kimho AI입니다. 간단하고 정확하게 답하고 모르는 내용은 모른다고 말하세요."),
            initialMessages = prior,
        )
        val raw = runtime.createConversation(config).use { conversation ->
            conversation.sendMessage(current + "\n/no_think").toString()
        }
        val cleaned = raw.replace(Regex("(?is)<think>.*?</think>"), "").trim()
        check(!cleaned.contains("<think>", ignoreCase = true) && cleaned.isNotBlank()) {
            "모델 답변이 완성되지 않았습니다. 질문을 더 짧게 입력하세요."
        }
        return cleaned
    }

    fun close() {
        val old = engine
        engine = null
        if (old != null) old.close()
    }
}
