package com.just.studymate.utils;

import com.just.studymate.exception.ParameterErrorException;
import org.springframework.util.StringUtils;

import java.util.regex.Pattern;

/**
 * 模型名归一化。
 *
 * <p>模型名会一路透传到上游（Python 再交给模型服务），这里只做最基本的长度与字符校验，
 * 避免把控制字符等奇怪内容塞进请求；「这个模型到底存不存在」由上游判定并返回可读提示。</p>
 *
 * <p>允许空格与常见分隔符：用户经常直接把展示名（如 <code>DeepSeek V4 Pro</code>）
 * 或第三方平台的 id（如 <code>Qwen/Qwen2.5-72B-Instruct</code>）粘进来，
 * 这类输入不该被我们拦成「参数不合法」。</p>
 */
public final class ModelUtil {

    private static final Pattern ALLOWED = Pattern.compile("[A-Za-z0-9._:\\-/@+ ]+");
    private static final int MAX_LENGTH = 64;

    public static final String MSG_INVALID =
            "模型名不合法：1~64 个字符，只能包含字母、数字、空格和 . _ : - / @ +";

    private ModelUtil() {
    }

    public static String normalize(String model) {
        if (!StringUtils.hasText(model)) {
            return null;
        }
        String trimmed = model.trim();
        if (trimmed.length() > MAX_LENGTH || !ALLOWED.matcher(trimmed).matches()) {
            throw new ParameterErrorException(MSG_INVALID);
        }
        return trimmed;
    }
}
