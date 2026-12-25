package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class AdminUserVO implements Serializable {
    private Long userId;
    private String username;
    private String nickname;
    private String email;
    private String major;
    private String grade;
    private String role;
    private Integer banned;
    private LocalDateTime createTime;
    private Integer docCount;
    private Integer questionCount;
    private Integer recordCount;
}
