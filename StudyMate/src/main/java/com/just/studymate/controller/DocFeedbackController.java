package com.just.studymate.controller;

import com.just.studymate.pojo.dto.DocFeedbackDTO;
import com.just.studymate.result.Result;
import com.just.studymate.service.DocFeedbackService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/doc-feedback")
public class DocFeedbackController {

    @Autowired
    private DocFeedbackService docFeedbackService;

    @PostMapping
    public Result submit(@RequestBody DocFeedbackDTO dto) {
        docFeedbackService.submit(dto);
        return Result.success();
    }
}
