package com.just.studymate.client.dto;

import com.fasterxml.jackson.core.JsonParser;
import com.fasterxml.jackson.core.JsonToken;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.DeserializationContext;
import com.fasterxml.jackson.databind.JsonDeserializer;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.annotation.JsonDeserialize;
import com.just.studymate.pojo.vo.ExerciseVO;
import lombok.Data;

import java.io.IOException;
import java.io.Serializable;
import java.util.ArrayList;
import java.util.List;

/**
 * P6 生成练习题的返回体（Java ↔ Python 内部接口）。
 *
 * <p>契约《智能学习助手-接口文档》v2.2 第 6 节 P6：{@code data} 形如
 * {@code {"exercises":[{no, type, question, options, answer, explanation}]}}。
 *
 * <p>为兼容早期 mock-python-server.js 直接返回数组的写法（{@code data:[...]}），
 * 这里用自定义反序列化器同时接受“对象 + exercises 字段”和“裸数组”两种形态，
 * 无论 Python 侧用哪种都不会出现反序列化失败。
 */
@Data
@JsonDeserialize(using = ExerciseData.Deserializer.class)
public class ExerciseData implements Serializable {

    private List<ExerciseVO> exercises = new ArrayList<>();

    /** 同时兼容 {"exercises":[...]} 与 [...] 两种 data 结构。 */
    public static class Deserializer extends JsonDeserializer<ExerciseData> {

        private static final TypeReference<List<ExerciseVO>> LIST_TYPE = new TypeReference<List<ExerciseVO>>() {
        };

        @Override
        public ExerciseData deserialize(JsonParser parser, DeserializationContext context) throws IOException {
            ExerciseData data = new ExerciseData();
            if (parser.currentToken() == JsonToken.START_ARRAY) {
                List<ExerciseVO> list = parser.readValueAs(LIST_TYPE);
                data.setExercises(list == null ? new ArrayList<>() : list);
                return data;
            }
            JsonNode node = parser.getCodec().readTree(parser);
            JsonNode array = node.get("exercises");
            if (array == null) {
                array = node.get("data");
            }
            if (array != null && array.isArray()) {
                ObjectMapper mapper = (ObjectMapper) parser.getCodec();
                List<ExerciseVO> list = mapper.convertValue(array, LIST_TYPE);
                data.setExercises(list == null ? new ArrayList<>() : list);
            }
            return data;
        }
    }
}
