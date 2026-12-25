package com.just.studymate.controller;

import com.just.studymate.context.BaseContext;
import com.just.studymate.pojo.dto.ModelSettingDTO;
import com.just.studymate.pojo.vo.ModelSettingVO;
import com.just.studymate.result.Result;
import com.just.studymate.service.ModelSettingService;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

/**
 * 设置页（B7）：用户填写自己的「模型名 + API 地址 + API Key」。
 *
 * <p>密钥只保存在服务端（AES-GCM 加密），接口只回显掩码。</p>
 */
@RestController
@RequestMapping("/api/settings/model")
@Slf4j
public class SettingsController {

    @Autowired
    private ModelSettingService modelSettingService;

    @GetMapping
    public Result<ModelSettingVO> get() {
        return Result.success(modelSettingService.getVO(BaseContext.getCurrentId()));
    }

    @PutMapping
    public Result<ModelSettingVO> save(@RequestBody ModelSettingDTO dto) {
        Long userId = BaseContext.getCurrentId();
        log.info("保存模型设置：userId={} model={} baseUrl={}", userId, dto.getModel(), dto.getBaseUrl());
        return Result.success(modelSettingService.save(userId, dto));
    }

    @DeleteMapping
    public Result<ModelSettingVO> reset() {
        return Result.success(modelSettingService.reset(BaseContext.getCurrentId()));
    }

    /** 用当前（或刚填的）配置发一次真实请求，验证地址/密钥/模型是否可用。 */
    @PostMapping("/test")
    public Result<Map<String, Object>> test(@RequestBody(required = false) ModelSettingDTO dto) {
        Long userId = BaseContext.getCurrentId();
        return Result.success(modelSettingService.test(userId, dto));
    }
}
