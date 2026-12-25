package com.just.studymate.client.dto;

import lombok.AllArgsConstructor;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.io.Serializable;

@Data
@AllArgsConstructor
@NoArgsConstructor
public class AiMessage implements Serializable {

    private String role;      // user / assistant
    private String content;
}
