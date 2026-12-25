package com.just.studymate.client.dto;

import lombok.Data;

import java.io.Serializable;
import java.util.List;

@Data
public class AiChatRequest implements Serializable {

    private Long userId;
    private Long sessionId;
    private List<AiMessage> messages;
    private String model;     // 为空 = Python 侧默认模型
    private String baseUrl;   // 为空 = Python 侧 .env 的地址
    private String apiKey;    // 为空 = Python 侧 .env 的密钥
}
