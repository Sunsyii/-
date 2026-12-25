package com.just.studymate.pojo.vo;

import com.fasterxml.jackson.annotation.JsonInclude;
import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
@JsonInclude(JsonInclude.Include.NON_NULL)
public class FeedbackVO implements Serializable {
    private Long id;
    private Long messageId;
    private Long userId;
    private String username;
    private String nickname;
    private String rating;          // useful / useless
    private String reason;
    private String correction;
    private String status;          // OPEN / IN_PROGRESS / RESOLVED / IGNORED
    private String adminNote;
    private Long sessionId;
    private String question;
    private String answer;
    private String model;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
}
