package com.just.studymate.service;

import com.just.studymate.client.AiClient;
import com.just.studymate.client.dto.AiResult;
import com.just.studymate.constant.MessageConstant;
import com.just.studymate.context.BaseContext;
import com.just.studymate.exception.AiServiceException;
import com.just.studymate.exception.ParameterErrorException;
import com.just.studymate.mapper.RagSampleMapper;
import com.just.studymate.pojo.dto.RagDebugDTO;
import com.just.studymate.pojo.dto.RagSampleDTO;
import com.just.studymate.pojo.entity.ModelSetting;
import com.just.studymate.pojo.entity.RagSample;
import com.just.studymate.pojo.vo.RagSampleVO;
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
public class RagService {

    @Autowired
    private AiClient aiClient;
    @Autowired
    private ModelSettingService modelSettingService;
    @Autowired
    private RagSampleMapper ragSampleMapper;
    @Autowired
    private AdminService adminService;

    public Map<String, Object> debug(RagDebugDTO dto) {
        adminService.requireAdmin();
        if (dto == null || dto.getDocIds() == null || dto.getDocIds().isEmpty()
                || !StringUtils.hasText(dto.getQuery()) || dto.getQuery().length() > 2000) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        ModelSetting target = modelSettingService.resolve(BaseContext.getCurrentId(), dto.getModel());
        Map<String, Object> req = new LinkedHashMap<>();
        req.put("docIds", dto.getDocIds());
        req.put("query", dto.getQuery());
        req.put("topK", dto.getTopK() == null ? 6 : dto.getTopK());
        req.put("useRewrite", dto.getUseRewrite() == null || dto.getUseRewrite());
        req.put("useRerank", dto.getUseRerank() == null || dto.getUseRerank());
        req.put("rrfK", dto.getRrfK() == null ? 60 : dto.getRrfK());
        req.put("bm25Weight", dto.getBm25Weight() == null ? 1.0 : dto.getBm25Weight());
        req.put("vectorWeight", dto.getVectorWeight() == null ? 1.0 : dto.getVectorWeight());
        req.put("exactWeight", dto.getExactWeight() == null ? 1.0 : dto.getExactWeight());
        req.put("chunkStrategy", StringUtils.hasText(dto.getChunkStrategy()) ? dto.getChunkStrategy() : "stored");
        req.put("chunkSize", dto.getChunkSize() == null ? 700 : dto.getChunkSize());
        req.put("chunkOverlap", dto.getChunkOverlap() == null ? 120 : dto.getChunkOverlap());
        req.put("model", target.getModel());
        req.put("baseUrl", target.getBaseUrl());
        req.put("apiKey", target.getApiKey());
        try {
            AiResult<Map<String, Object>> resp = aiClient.ragDebug(req);
            if (!resp.isSuccess() || resp.getData() == null) {
                throw new AiServiceException(resp.getMsg() == null ? MessageConstant.AI_SERVICE_BUSY : resp.getMsg());
            }
            return resp.getData();
        } catch (FeignException e) {
            log.error("调用检索调试失败：", e);
            throw new AiServiceException(MessageConstant.AI_SERVICE_BUSY);
        }
    }

    public List<RagSampleVO> listSamples() {
        adminService.requireAdmin();
        List<RagSampleVO> result = new ArrayList<>();
        for (RagSample sample : ragSampleMapper.listByUser(BaseContext.getCurrentId())) {
            result.add(toVO(sample));
        }
        return result;
    }

    public RagSampleVO addSample(RagSampleDTO dto) {
        adminService.requireAdmin();
        if (dto == null || !StringUtils.hasText(dto.getQuery()) || dto.getQuery().length() > 500) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        String name = StringUtils.hasText(dto.getName()) ? dto.getName().trim() : dto.getQuery().substring(0, Math.min(30, dto.getQuery().length()));
        if (name.length() > 80) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        RagSample sample = new RagSample();
        sample.setUserId(BaseContext.getCurrentId());
        sample.setName(name);
        sample.setQuery(dto.getQuery().trim());
        sample.setDocIds(JsonUtil.toJson(dto.getDocIds() == null ? List.of() : dto.getDocIds()));
        sample.setConfig(JsonUtil.toJson(dto.getConfig() == null ? Map.of() : dto.getConfig()));
        sample.setCreateTime(LocalDateTime.now());
        ragSampleMapper.insert(sample);
        return toVO(sample);
    }

    public void deleteSample(Long id) {
        adminService.requireAdmin();
        ragSampleMapper.delete(id, BaseContext.getCurrentId());
    }

    private RagSampleVO toVO(RagSample sample) {
        RagSampleVO vo = new RagSampleVO();
        vo.setId(sample.getId());
        vo.setName(sample.getName());
        vo.setQuery(sample.getQuery());
        List<Long> ids = JsonUtil.parseLongList(sample.getDocIds());
        vo.setDocIds(ids == null ? new ArrayList<>() : ids);
        vo.setConfig(JsonUtil.parseMap(sample.getConfig()));
        vo.setCreateTime(sample.getCreateTime());
        return vo;
    }
}
