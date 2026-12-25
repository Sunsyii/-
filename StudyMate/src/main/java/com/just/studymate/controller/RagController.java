package com.just.studymate.controller;

import com.just.studymate.pojo.dto.RagDebugDTO;
import com.just.studymate.pojo.dto.RagSampleDTO;
import com.just.studymate.pojo.vo.RagSampleVO;
import com.just.studymate.result.Result;
import com.just.studymate.service.RagService;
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
@RequestMapping("/api/rag")
public class RagController {

    @Autowired
    private RagService ragService;

    @PostMapping("/debug")
    public Result<Map<String, Object>> debug(@RequestBody RagDebugDTO dto) {
        return Result.success(ragService.debug(dto));
    }

    @GetMapping("/samples")
    public Result<List<RagSampleVO>> samples() {
        return Result.success(ragService.listSamples());
    }

    @PostMapping("/samples")
    public Result<RagSampleVO> addSample(@RequestBody RagSampleDTO dto) {
        return Result.success(ragService.addSample(dto));
    }

    @DeleteMapping("/samples/{id}")
    public Result deleteSample(@PathVariable Long id) {
        ragService.deleteSample(id);
        return Result.success();
    }
}
