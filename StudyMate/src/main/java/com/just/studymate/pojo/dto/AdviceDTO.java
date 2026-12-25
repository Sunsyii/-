package com.just.studymate.pojo.dto;

import lombok.Data;

import java.io.Serializable;
import java.util.List;

@Data
public class AdviceDTO implements Serializable {

    private List<String> weakPoints;   // 1~10 个
}
