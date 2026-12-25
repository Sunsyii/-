package com.just.studymate.pojo.entity;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class User implements Serializable {

    private Long id;
    private String username;
    private String password;
    private String nickname;
    private String email;
    private String major;
    private String grade;
    private String avatar;
    private String role;              // USER / ADMIN
    private Integer banned;           // 0 正常 / 1 封禁
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
}
