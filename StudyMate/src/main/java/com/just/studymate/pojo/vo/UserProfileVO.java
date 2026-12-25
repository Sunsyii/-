package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class UserProfileVO implements Serializable {

    private Long userId;
    private String username;
    private String nickname;
    private String email;
    private String major;
    private String grade;
    private String avatar;
    private String role;
    private LocalDateTime createTime;
}
