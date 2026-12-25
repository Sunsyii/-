package com.just.studymate.pojo.dto;

import lombok.Data;

import java.io.Serializable;

@Data
public class CommunityVisibilityDTO implements Serializable {
    private String visibility;   // PUBLIC / PRIVATE
}
