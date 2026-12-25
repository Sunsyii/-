package com.just.studymate.client.dto;

import lombok.Data;

import java.io.Serializable;

@Data
public class AiResult<T> implements Serializable {

    private Integer code;
    private String msg;
    private T data;

    public boolean isSuccess() {
        return code != null && code == 1;
    }
}
