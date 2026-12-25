package com.just.studymate.service;

import com.just.studymate.client.AiClient;
import com.just.studymate.client.dto.AiResult;
import com.just.studymate.constant.MessageConstant;
import com.just.studymate.context.BaseContext;
import com.just.studymate.exception.AiServiceException;
import com.just.studymate.exception.BaseException;
import com.just.studymate.exception.ParameterErrorException;
import com.just.studymate.mapper.DocMapper;
import com.just.studymate.mapper.EvalSampleMapper;
import com.just.studymate.pojo.dto.EvalRunDTO;
import com.just.studymate.pojo.dto.EvalSampleDTO;
import com.just.studymate.pojo.entity.Doc;
import com.just.studymate.pojo.entity.EvalSample;
import com.just.studymate.pojo.entity.ModelSetting;
import com.just.studymate.pojo.vo.EvalSampleVO;
import com.just.studymate.utils.JsonUtil;
import feign.FeignException;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Service
@Slf4j
public class EvalService {

    @Autowired
    private EvalSampleMapper evalSampleMapper;
    @Autowired
    private DocMapper docMapper;
    @Autowired
    private AiClient aiClient;
    @Autowired
    private ModelSettingService modelSettingService;
    @Autowired
    private AdminService adminService;

    public List<EvalSampleVO> listSamples() {
        adminService.requireAdmin();
        List<EvalSampleVO> result = new ArrayList<>();
        for (EvalSample sample : evalSampleMapper.listByUser(BaseContext.getCurrentId())) {
            result.add(toVO(sample));
        }
        return result;
    }

    public EvalSampleVO addSample(EvalSampleDTO dto) {
        adminService.requireAdmin();
        Long userId = BaseContext.getCurrentId();
        if (dto == null || !StringUtils.hasText(dto.getQuestion()) || dto.getQuestion().length() > 2000) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        if (dto.getExpectedDocId() != null) {
            Doc doc = docMapper.getById(dto.getExpectedDocId());
            if (doc == null) throw new BaseException(MessageConstant.DOC_NOT_FOUND);
            if (!doc.getUserId().equals(userId)) throw new BaseException(MessageConstant.NO_PERMISSION);
        }
        EvalSample sample = new EvalSample();
        sample.setUserId(userId);
        sample.setQuestion(dto.getQuestion().trim());
        sample.setExpectedDocId(dto.getExpectedDocId());
        sample.setExpectedKeywords(JsonUtil.toJson(dto.getExpectedKeywords() == null ? List.of() : dto.getExpectedKeywords()));
        sample.setExpectedAnswer(dto.getExpectedAnswer() == null ? null : dto.getExpectedAnswer().trim());
        sample.setAnswerable(dto.getAnswerable() == null || dto.getAnswerable() ? 1 : 0);
        sample.setCategory(dto.getCategory());
        sample.setCreateTime(LocalDateTime.now());
        evalSampleMapper.insert(sample);
        return toVO(sample);
    }

    public void deleteSample(Long id) {
        adminService.requireAdmin();
        evalSampleMapper.delete(id, BaseContext.getCurrentId());
    }

    public Map<String, Object> run(EvalRunDTO dto) {
        adminService.requireAdmin();
        Long userId = BaseContext.getCurrentId();
        if (dto == null || dto.getDocIds() == null || dto.getDocIds().isEmpty()) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        for (Long docId : dto.getDocIds()) {
            Doc doc = docMapper.getById(docId);
            if (doc == null) throw new BaseException(MessageConstant.DOC_NOT_FOUND);
            if (!doc.getUserId().equals(userId)) throw new BaseException(MessageConstant.NO_PERMISSION);
        }

        List<Map<String, Object>> samples = new ArrayList<>();
        List<EvalSampleDTO> source = dto.getSamples();
        if (source == null || source.isEmpty()) {
            source = new ArrayList<>();
            for (EvalSample s : evalSampleMapper.listByUser(userId)) {
                EvalSampleDTO item = new EvalSampleDTO();
                item.setQuestion(s.getQuestion());
                item.setExpectedDocId(s.getExpectedDocId());
                item.setExpectedKeywords(parseKeywords(s.getExpectedKeywords()));
                item.setExpectedAnswer(s.getExpectedAnswer());
                item.setAnswerable(s.getAnswerable() == null || s.getAnswerable() == 1);
                item.setCategory(s.getCategory());
                source.add(item);
            }
        }
        if (source.isEmpty()) {
            throw new ParameterErrorException("请先添加评测样例");
        }
        if (source.size() > 50) {
            source = source.subList(0, 50);
        }
        for (EvalSampleDTO s : source) {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("question", s.getQuestion());
            m.put("expectedDocId", s.getExpectedDocId());
            m.put("expectedKeywords", s.getExpectedKeywords() == null ? List.of() : s.getExpectedKeywords());
            m.put("expectedAnswer", s.getExpectedAnswer() == null ? "" : s.getExpectedAnswer());
            m.put("answerable", s.getAnswerable() == null || s.getAnswerable());
            m.put("category", s.getCategory() == null ? "" : s.getCategory());
            samples.add(m);
        }

        ModelSetting target = modelSettingService.resolve(userId, dto.getModel());
        Map<String, Object> req = new LinkedHashMap<>();
        req.put("userId", userId);
        req.put("docIds", dto.getDocIds());
        req.put("samples", samples);
        req.put("topK", dto.getTopK() == null ? 10 : dto.getTopK());
        if (dto.getExperiments() != null && !dto.getExperiments().isEmpty()) {
            req.put("experiments", dto.getExperiments());
        }
        req.put("model", target.getModel());
        req.put("baseUrl", target.getBaseUrl());
        req.put("apiKey", target.getApiKey());
        try {
            AiResult<Map<String, Object>> resp = aiClient.ragEvaluate(req);
            if (!resp.isSuccess() || resp.getData() == null) {
                throw new AiServiceException(resp.getMsg() == null ? MessageConstant.AI_SERVICE_BUSY : resp.getMsg());
            }
            return resp.getData();
        } catch (FeignException e) {
            log.error("调用评测服务失败：", e);
            throw new AiServiceException("评测耗时较长或 AI 服务异常，请缩小样例数量后重试");
        }
    }

    public Map<String, Object> evaluateTools(Map<String, Object> body) {
        adminService.requireAdmin();
        String point = body == null || body.get("knowledgePoint") == null ? "" : String.valueOf(body.get("knowledgePoint")).trim();
        if (point.isEmpty() || point.length() > 50) {
            throw new ParameterErrorException("请填写 1~50 字的知识点");
        }
        Object weakRaw = body == null ? null : body.get("weakPoints");
        List<String> weak = new ArrayList<>();
        if (weakRaw instanceof List<?> list) {
            for (Object item : list) {
                String text = String.valueOf(item).trim();
                if (!text.isEmpty() && text.length() <= 50) weak.add(text);
            }
        }
        if (weak.isEmpty()) weak.add(point);
        if (weak.size() > 3) weak = weak.subList(0, 3);
        ModelSetting target = modelSettingService.resolve(BaseContext.getCurrentId(),
                body.get("model") == null ? null : String.valueOf(body.get("model")));
        Map<String, Object> req = new LinkedHashMap<>();
        req.put("knowledgePoint", point);
        req.put("weakPoints", weak);
        req.put("model", target.getModel());
        req.put("baseUrl", target.getBaseUrl());
        req.put("apiKey", target.getApiKey());
        try {
            AiResult<Map<String, Object>> resp = aiClient.toolsEvaluate(req);
            if (!resp.isSuccess() || resp.getData() == null) {
                throw new AiServiceException(resp.getMsg() == null ? MessageConstant.AI_SERVICE_BUSY : resp.getMsg());
            }
            return resp.getData();
        } catch (FeignException e) {
            log.error("调用学习工具评测失败：", e);
            throw new AiServiceException("学习工具评测耗时较长或 AI 服务异常，请稍后重试");
        }
    }

    private List<String> parseKeywords(String json) {
        List<String> list = JsonUtil.parseStringList(json);
        return list == null ? new ArrayList<>() : list;
    }

    private EvalSampleVO toVO(EvalSample sample) {
        EvalSampleVO vo = new EvalSampleVO();
        vo.setId(sample.getId());
        vo.setQuestion(sample.getQuestion());
        vo.setExpectedDocId(sample.getExpectedDocId());
        vo.setExpectedKeywords(parseKeywords(sample.getExpectedKeywords()));
        vo.setExpectedAnswer(sample.getExpectedAnswer());
        vo.setAnswerable(sample.getAnswerable() == null || sample.getAnswerable() == 1);
        vo.setCategory(sample.getCategory());
        vo.setCreateTime(sample.getCreateTime());
        return vo;
    }
}
