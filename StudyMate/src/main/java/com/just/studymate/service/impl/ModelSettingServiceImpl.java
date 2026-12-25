package com.just.studymate.service.impl;

import com.just.studymate.client.AiClient;
import com.just.studymate.client.dto.AiModelsData;
import com.just.studymate.client.dto.AiResult;
import com.just.studymate.client.dto.AiTestModelData;
import com.just.studymate.client.dto.AiTestModelRequest;
import com.just.studymate.constant.MessageConstant;
import com.just.studymate.exception.AiServiceException;
import com.just.studymate.exception.ParameterErrorException;
import com.just.studymate.mapper.ModelSettingMapper;
import com.just.studymate.pojo.dto.ModelSettingDTO;
import com.just.studymate.pojo.entity.ModelSetting;
import com.just.studymate.pojo.vo.ModelSettingVO;
import com.just.studymate.properties.JwtProperties;
import com.just.studymate.service.ModelSettingService;
import com.just.studymate.utils.CryptoUtil;
import com.just.studymate.utils.ModelUtil;
import feign.FeignException;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.regex.Pattern;

/**
 * 用户自定义模型设置。
 *
 * <p>优先级：请求里显式指定的模型 &gt; 用户设置里的模型 &gt; Python .env 的默认模型；
 * 连接（API 地址 / 密钥）只用用户设置，为空则由 Python 回落到 .env。</p>
 */
@Service
@Slf4j
public class ModelSettingServiceImpl implements ModelSettingService {

    private static final int MAX_BASE_URL = 255;
    private static final int MAX_API_KEY = 512;
    private static final Pattern BASE_URL_PATTERN =
            Pattern.compile("^https?://[^\\s]+$", Pattern.CASE_INSENSITIVE);

    @Autowired
    private ModelSettingMapper modelSettingMapper;
    @Autowired
    private JwtProperties jwtProperties;
    @Autowired
    private AiClient aiClient;

    @Override
    public ModelSetting resolve(Long userId, String requestedModel) {
        ModelSetting saved = load(userId);
        String model = trimToNull(ModelUtil.normalize(requestedModel));
        if (model == null && saved != null) {
            model = trimToNull(saved.getModel());
        }
        ModelSetting target = new ModelSetting();
        target.setModel(model);
        if (saved != null) {
            target.setBaseUrl(trimToNull(saved.getBaseUrl()));
            target.setApiKey(trimToNull(saved.getApiKey()));
        }
        return target;
    }

    @Override
    public ModelSettingVO getVO(Long userId) {
        ModelSetting saved = load(userId);
        ModelSettingVO vo = new ModelSettingVO();
        vo.setDefaultModel(globalDefaultModel());
        if (saved == null) {
            vo.setSource("default");
            return vo;
        }
        vo.setModel(trimToNull(saved.getModel()));
        vo.setBaseUrl(trimToNull(saved.getBaseUrl()));
        vo.setApiKeySet(StringUtils.hasText(saved.getApiKey()));
        vo.setApiKeyMasked(mask(saved.getApiKey()));
        vo.setUpdateTime(saved.getUpdateTime());
        boolean custom = vo.getModel() != null || vo.getBaseUrl() != null || vo.isApiKeySet();
        vo.setSource(custom ? "user" : "default");
        return vo;
    }

    @Override
    public ModelSettingVO save(Long userId, ModelSettingDTO dto) {
        if (dto == null) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        ModelSetting existing = load(userId);
        String model = trimToNull(ModelUtil.normalize(dto.getModel()));
        String baseUrl = trimToNull(dto.getBaseUrl());
        String apiKey = trimToNull(dto.getApiKey());
        validate(baseUrl, apiKey);

        // 密钥留空 = 不修改已保存的密钥（前端只回显掩码，拿不到明文）
        if (apiKey == null && existing != null) {
            apiKey = trimToNull(existing.getApiKey());
        }
        if (model == null && baseUrl == null && apiKey == null) {
            modelSettingMapper.deleteByUserId(userId);
            log.info("用户 {} 清空了模型设置，回到系统默认", userId);
            return getVO(userId);
        }

        ModelSetting row = new ModelSetting();
        row.setUserId(userId);
        row.setModel(model);
        row.setBaseUrl(baseUrl);
        row.setApiKey(apiKey == null ? null : CryptoUtil.encrypt(apiKey, jwtProperties.getSecretKey()));
        modelSettingMapper.upsert(row);
        log.info("用户 {} 更新模型设置：model={} baseUrl={} key={}", userId, model, baseUrl, apiKey == null ? "无" : "已配置");
        return getVO(userId);
    }

    @Override
    public ModelSettingVO reset(Long userId) {
        modelSettingMapper.deleteByUserId(userId);
        log.info("用户 {} 恢复系统默认模型配置", userId);
        return getVO(userId);
    }

    @Override
    public Map<String, Object> test(Long userId, ModelSettingDTO dto) {
        ModelSetting saved = load(userId);
        ModelSettingDTO input = dto == null ? new ModelSettingDTO() : dto;

        String model = trimToNull(ModelUtil.normalize(input.getModel()));
        if (model == null && saved != null) {
            model = trimToNull(saved.getModel());
        }
        String baseUrl = trimToNull(input.getBaseUrl());
        if (baseUrl == null && saved != null) {
            baseUrl = trimToNull(saved.getBaseUrl());
        }
        String apiKey = trimToNull(input.getApiKey());
        if (apiKey == null && saved != null) {
            apiKey = trimToNull(saved.getApiKey());
        }
        validate(baseUrl, apiKey);

        AiTestModelRequest request = new AiTestModelRequest();
        request.setModel(model);
        request.setBaseUrl(baseUrl);
        request.setApiKey(apiKey);

        AiResult<AiTestModelData> resp;
        try {
            resp = aiClient.testModel(request);
        } catch (FeignException e) {
            log.error("调用模型连通性测试失败：", e);
            throw new AiServiceException(MessageConstant.AI_SERVICE_BUSY);
        }
        if (!resp.isSuccess() || resp.getData() == null) {
            throw new AiServiceException(resp.getMsg() == null ? MessageConstant.AI_SERVICE_BUSY : resp.getMsg());
        }
        AiTestModelData data = resp.getData();
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("ok", Boolean.TRUE);
        result.put("model", data.getModel());
        result.put("baseUrl", data.getBaseUrl());
        result.put("reply", data.getReply());
        return result;
    }

    // ------------------------------------------------------------------ 内部

    private ModelSetting load(Long userId) {
        if (userId == null) {
            return null;
        }
        ModelSetting row = modelSettingMapper.getByUserId(userId);
        if (row == null) {
            return null;
        }
        String plain = CryptoUtil.decrypt(row.getApiKey(), jwtProperties.getSecretKey());
        if (row.getApiKey() != null && plain == null) {
            log.warn("用户 {} 的 API Key 解密失败（密钥可能已更换），按未配置处理", userId);
        }
        row.setApiKey(plain);
        return row;
    }

    private String globalDefaultModel() {
        try {
            AiResult<AiModelsData> resp = aiClient.models();
            if (resp.isSuccess() && resp.getData() != null) {
                return resp.getData().getDefaultModel();
            }
        } catch (Exception e) {
            log.warn("获取系统默认模型失败：{}", e.getMessage());
        }
        return null;
    }

    private void validate(String baseUrl, String apiKey) {
        if (baseUrl != null && (baseUrl.length() > MAX_BASE_URL || !BASE_URL_PATTERN.matcher(baseUrl).matches())) {
            throw new ParameterErrorException("API 地址不合法：需以 http:// 或 https:// 开头，且不超过 255 个字符");
        }
        if (apiKey != null && apiKey.length() > MAX_API_KEY) {
            throw new ParameterErrorException("API Key 太长，最多 512 个字符");
        }
    }

    private String trimToNull(String value) {
        if (value == null) {
            return null;
        }
        String trimmed = value.trim();
        return trimmed.isEmpty() ? null : trimmed;
    }

    private String mask(String apiKey) {
        if (!StringUtils.hasText(apiKey)) {
            return null;
        }
        String tail = apiKey.length() <= 4 ? "" : apiKey.substring(apiKey.length() - 4);
        return "****" + tail;
    }
}
