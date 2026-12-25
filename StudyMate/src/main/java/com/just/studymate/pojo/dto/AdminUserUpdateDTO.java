package com.just.studymate.pojo.dto;

import lombok.Data;

import java.io.Serializable;

@Data
public class AdminUserUpdateDTO implements Serializable {
    private String nickname;
    private String email;
    private String major;
    private String grade;
    private Boolean banned;
}
