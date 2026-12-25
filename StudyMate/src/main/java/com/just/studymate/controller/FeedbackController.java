package com.just.studymate.controller;

import com.just.studymate.pojo.dto.FeedbackDTO;
import com.just.studymate.pojo.vo.FeedbackVO;
import com.just.studymate.result.Result;
import com.just.studymate.service.FeedbackService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/feedback")
public class FeedbackController {

    @Autowired
    private FeedbackService feedbackService;

    @PostMapping
    public Result<FeedbackVO> submit(@RequestBody FeedbackDTO dto) {
        return Result.success(feedbackService.submit(dto));
    }
}
