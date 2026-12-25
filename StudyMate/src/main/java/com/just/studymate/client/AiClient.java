package com.just.studymate.client;

import com.just.studymate.client.dto.AdviceData;
import com.just.studymate.client.dto.AdviceRequest;
import com.just.studymate.client.dto.AiChatData;
import com.just.studymate.client.dto.AiChatRequest;
import com.just.studymate.client.dto.AiModelsData;
import com.just.studymate.client.dto.AiResult;
import com.just.studymate.client.dto.AiTestModelData;
import com.just.studymate.client.dto.AiTestModelRequest;
import com.just.studymate.client.dto.DocDeleteRequest;
import com.just.studymate.client.dto.DocParseData;
import com.just.studymate.client.dto.DocQaData;
import com.just.studymate.client.dto.DocQaRequest;
import com.just.studymate.client.dto.ExerciseData;
import com.just.studymate.client.dto.ExerciseRequest;
import com.just.studymate.client.dto.SummaryData;
import com.just.studymate.client.dto.SummaryRequest;
import org.springframework.cloud.openfeign.FeignClient;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestPart;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.multipart.MultipartFile;

import java.util.List;
import java.util.Map;

@FeignClient(name = "ai-service", url = "${python.base-url}")
public interface AiClient {

    @GetMapping("/health")
    AiResult<Object> health();

    @GetMapping("/ai/models")
    AiResult<AiModelsData> models();

    @PostMapping("/ai/test-model")
    AiResult<AiTestModelData> testModel(@RequestBody AiTestModelRequest request);

    @PostMapping("/ai/chat")
    AiResult<AiChatData> chat(@RequestBody AiChatRequest request);

    @PostMapping("/ai/qa-docs")
    AiResult<DocQaData> qaDocs(@RequestBody DocQaRequest request);

    @PostMapping(value = "/doc/parse", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    AiResult<DocParseData> parseDoc(@RequestPart("file") MultipartFile file,
                                    @RequestParam("docId") Long docId,
                                    @RequestParam("userId") Long userId,
                                    @RequestParam(value = "course", required = false) String course,
                                    @RequestParam(value = "chapter", required = false) String chapter,
                                    @RequestParam(value = "version", required = false) String version);

    @PostMapping("/doc/delete")
    AiResult<Object> deleteDoc(@RequestBody DocDeleteRequest request);

    @PostMapping("/generate/exercise")
    AiResult<ExerciseData> genExercise(@RequestBody ExerciseRequest request);

    @PostMapping("/generate/summary")
    AiResult<SummaryData> genSummary(@RequestBody SummaryRequest request);

    @PostMapping("/generate/advice")
    AiResult<AdviceData> genAdvice(@RequestBody AdviceRequest request);

    // ---------------- RAG 增强 / 检索调试 / 评测（Java 代理 Python） ----------------
    @PostMapping("/rag/debug")
    AiResult<Map<String, Object>> ragDebug(@RequestBody Map<String, Object> request);

    @PostMapping("/rag/chunks/preview")
    AiResult<Map<String, Object>> previewChunks(@RequestBody Map<String, Object> request);

    @PostMapping("/rag/reindex")
    AiResult<Map<String, Object>> reindex(@RequestBody Map<String, Object> request);

    @PostMapping("/rag/evaluate")
    AiResult<Map<String, Object>> ragEvaluate(@RequestBody Map<String, Object> request);

    @PostMapping("/rag/meta")
    AiResult<Map<String, Object>> syncRagMeta(@RequestBody Map<String, Object> request);

    @GetMapping("/rag/logs")
    AiResult<List<Map<String, Object>>> ragLogs();

    @PostMapping("/rag/tools/evaluate")
    AiResult<Map<String, Object>> toolsEvaluate(@RequestBody Map<String, Object> request);
}
