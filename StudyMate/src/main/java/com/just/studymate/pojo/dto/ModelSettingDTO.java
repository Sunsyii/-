package com.just.studymate.pojo.dto;

import lombok.Data;

import java.io.Serializable;

/** 设置页提交的模型配置；apiKey 留空表示「不修改已保存的密钥」。 */
@Data
public class ModelSettingDTO implements Serializable {

    private String model;
    private String baseUrl;
    private String apiKey;
}
