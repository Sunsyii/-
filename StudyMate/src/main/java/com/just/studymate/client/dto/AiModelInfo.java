package com.just.studymate.client.dto;

import lombok.Data;

import java.io.Serializable;

/** Python /ai/models 返回的单个模型项。 */
@Data
public class AiModelInfo implements Serializable {

    private String id;
    private String label;
}
