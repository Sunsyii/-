package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

/** 设置页回显：密钥只给掩码，绝不下发明文。 */
@Data
public class ModelSettingVO implements Serializable {

    private String model;
    private String baseUrl;
    private boolean apiKeySet;
    private String apiKeyMasked;
    /** user = 使用我的配置；default = 使用系统默认 */
    private String source;
    /** 系统默认模型（来自 Python 的 .env 配置），用于页面提示 */
    private String defaultModel;
    private LocalDateTime updateTime;
}
