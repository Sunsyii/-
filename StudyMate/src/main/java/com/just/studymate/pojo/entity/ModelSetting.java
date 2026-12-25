package com.just.studymate.pojo.entity;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

/** 用户自定义模型设置（设置页 B7）。API Key 在库中为密文。 */
@Data
public class ModelSetting implements Serializable {

    private Long userId;
    private String model;      // 模型名，如 deepseek-flash
    private String baseUrl;    // OpenAI 兼容地址，如 https://api.deepseek.com
    private String apiKey;     // 库中存密文；service 返回给内部使用时是明文
    private LocalDateTime updateTime;
}
