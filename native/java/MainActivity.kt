package com.wenfangdang.app

import android.content.res.Configuration
import android.os.Build
import android.os.Bundle
import android.webkit.JavascriptInterface
import android.webkit.WebView
import androidx.appcompat.app.AppCompatActivity
import androidx.appcompat.app.AppCompatDelegate
import androidx.core.os.LocaleListCompat

/**
 * 文方档的 per-app language 宿主。
 *
 * 三件事：
 *  1. 读写系统给本应用设定的语言（Android 13+ 系统入口 + AppCompatDelegate）。
 *  2. 把「应用语言 → 系统语言」的优先级列表通过 JS bridge 交给 WebView，
 *     替代 navigator.languages（后者永远只反映整机语言，不反映 per-app 选择）。
 *  3. 桌面图标名与本应用界面语言保持一致（由各 values-xx/strings.xml 提供）。
 *
 * WebView 侧无需改动即可工作：window.WFDNative.getLanguages() 返回 JSON 数组，
 * 例如 ["en-US","zh-CN"]；bridge 不存在时前端自动退回 navigator.languages。
 */
class MainActivity : AppCompatActivity() {

    private lateinit var webView: WebView

    override fun onCreate(savedInstanceState: Bundle?) {
        // 必须在 super.onCreate 之前设置，否则不会生效
        AppCompatDelegate.setApplicationLocales(desiredLocales())
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)

        webView = findViewById(R.id.webView)
        webView.settings.javaScriptEnabled = true
        webView.addJavascriptInterface(LocaleBridge(), "WFDNative")
        webView.clearCache(true)
        webView.loadUrl("file:///android_asset/index.html?b=" + BuildConfig.VERSION_CODE)
    }

    /** 应用语言（per-app，Android 13+ 由系统入口写入）；为空表示跟随系统 */
    private fun appLocales(): LocaleListCompat =
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            AppCompatDelegate.getApplicationLocales()
        } else {
            LocaleListCompat.getEmptyLocaleList()
        }

    /** 应用语言优先，其后补上系统语言，交给前端做「最接近的已支持语言」匹配 */
    private fun desiredLocales(): LocaleListCompat = appLocales()

    private fun languageTags(): List<String> {
        val picked = appLocales()
        val tags = mutableListOf<String>()
        for (i in 0 until picked.size()) {
            picked[i]?.let { tags.add(it.toLanguageTag()) }
        }
        val system = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.N) {
            resources.configuration.locales
        } else {
            @Suppress("DEPRECATION")
            listOf(resources.configuration.locale)
        }
        for (i in 0 until system.size()) {
            val tag = system[i].toLanguageTag()
            if (!tags.contains(tag)) tags.add(tag)
        }
        return tags
    }

    /** 前端语言码归一到 BCP-47：ja → ja-JP、ko → ko-KR、zh → zh-CN */
    private fun normalizeTag(tag: String): String {
        val raw = tag.trim().replace('_', '-')
        return when (raw.lowercase()) {
            "ja", "ja-jp" -> "ja-JP"
            "ko", "ko-kr" -> "ko-KR"
            "zh", "zh-cn", "zh-hans" -> "zh-CN"
            "zh-tw", "zh-hk", "zh-mo", "zh-hant" -> "zh-Hant"
            "ru", "ru-ru" -> "ru-RU"
            "en", "en-us" -> "en"
            "es", "es-es" -> "es-ES"
            "fr", "fr-fr" -> "fr-FR"
            "de", "de-de" -> "de-DE"
            "hi", "hi-in" -> "hi-IN"
            "pl", "pl-pl" -> "pl-PL"
            "it", "it-it" -> "it-IT"
            "pt", "pt-br", "pt-brazil" -> "pt-BR"
            "sv", "sv-se", "sv-fi" -> "sv-SE"
            /* 阿拉伯语按语言级下发：ar-SA / ar-EG 等区域变体统一落到 ar，
               避免系统在 localeConfig 里找不到精确匹配而回退到默认语言 */
            "ar", "ar-sa", "ar-eg", "ar-ae", "ar-kw", "ar-qa", "ar-bh", "ar-om",
            "ar-jo", "ar-lb", "ar-sy", "ar-iq", "ar-ye", "ar-ps", "ar-sd", "ar-ly",
            "ar-tn", "ar-dz", "ar-ma", "ar-mr", "ar-td", "ar-km", "ar-dj", "ar-so",
            "ar-ss", "ar-er", "ar-eh", "ar-001" -> "ar"
            "el", "el-gr", "el-cy" -> "el-GR"
            /* 文言：lzh 是合法的 BCP-47 语言子标签（ISO 639-3）。
               lzh 之外还接受 zh-lzh，方便手写/调试时传参 */
            "lzh", "zh-lzh" -> "lzh"
            /* 古白话没有独立子标签，和繁体共用 zh-Hant 资源（界面文案由前端区分） */
            "zh_classic", "zh-classic", "zh-hant-classic" -> "zh-Hant"
            else -> raw
        }
    }

    inner class LocaleBridge {
        /** 返回 JSON 数组字符串，前端 JSON.parse 后按序匹配 */
        @JavascriptInterface
        fun getLanguages(): String {
            val quoted = languageTags().joinToString(",") { "\"" + it.replace("\"", "") + "\"" }
            return "[$quoted]"
        }

        /** 前端切换语言时调用；传 "auto" 表示跟随系统 */
        @JavascriptInterface
        fun setLanguage(tag: String) {
            val locales = if (tag.isBlank() || tag == "auto") {
                LocaleListCompat.getEmptyLocaleList()
            } else {
                LocaleListCompat.forLanguageTags(normalizeTag(tag))
            }
            runOnUiThread {
                AppCompatDelegate.setApplicationLocales(locales)
                recreate()
            }
        }

        /** 应用名按当前界面语言显示（供前端核对） */
        @JavascriptInterface
        fun getAppLabel(): String = applicationInfo.loadLabel(packageManager).toString()
    }

    override fun onConfigurationChanged(newConfig: Configuration) {
        super.onConfigurationChanged(newConfig)
        webView.evaluateJavascript(
            "window.dispatchEvent(new Event('languagechange'))",
            null
        )
    }
}
