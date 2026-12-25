package com.just.studymate.controller;

import com.just.studymate.pojo.dto.EvalRunDTO;
import com.just.studymate.pojo.dto.EvalSampleDTO;
import com.just.studymate.pojo.vo.EvalSampleVO;
import com.just.studymate.result.Result;
import com.just.studymate.service.EvalService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/eval")
public class EvalController {

    @Autowired
    private EvalService evalService;

    @GetMapping("/samples")
    public Result<List<EvalSampleVO>> samples() {
        return Result.success(evalService.listSamples());
    }

    @PostMapping("/samples")
    public Result<EvalSampleVO> addSample(@RequestBody EvalSampleDTO dto) {
        return Result.success(evalService.addSample(dto));
    }

    @DeleteMapping("/samples/{id}")
    public Result deleteSample(@PathVariable Long id) {
        evalService.deleteSample(id);
        return Result.success();
    }

    @PostMapping("/run")
    public Result<Map<String, Object>> run(@RequestBody EvalRunDTO dto) {
        return Result.success(evalService.run(dto));
    }

    @PostMapping("/tools/evaluate")
    public Result<Map<String, Object>> evaluateTools(@RequestBody Map<String, Object> body) {
        return Result.success(evalService.evaluateTools(body));
    }
}
