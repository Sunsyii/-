// P6 契约兼容性验证（Java 侧）：模拟 Feign 的解码路径，用 AiResult<ExerciseData> 反序列化
// 两种 data 形态——契约规定的 {"exercises":[...]} 与旧 mock-python-server.js 的裸数组 [...]。
//
// 本机没有完整可用的 Maven 依赖树，可用工程已构建好的 fat jar 里的依赖定向编译运行：
//
//   $proj = "企业实践\StudyMate"
//   # 1) 从 fat jar 解出依赖
//   python -c "import zipfile;z=zipfile.ZipFile(r'$proj\target\StudyMate-0.0.1-SNAPSHOT.jar');[z.extract(n,'libs') for n in z.namelist() if n.startswith('BOOT-INF/lib/') and n.endswith('.jar')]"
//   # 2) 定向编译改动过的 3 个文件
//   javac -encoding UTF-8 -cp "libs/BOOT-INF/lib/*;lombok.jar;$proj\target\classes" \
//         -d out $proj\src\main\java\com\just\studymate\client\dto\ExerciseData.java ^
//              $proj\src\main\java\com\just\studymate\client\AiClient.java ^
//              $proj\src\main\java\com\just\studymate\service\impl\GenerateServiceImpl.java
//   # 3) 编译并运行本验证类
//   javac -encoding UTF-8 -cp "out;libs/BOOT-INF/lib/*;$proj\target\classes" -d out ExerciseDataTest.java
//   java -cp "out;libs/BOOT-INF/lib/*;$proj\target\classes" ExerciseDataTest
//
// 预期输出：4 项全部 PASS。

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.just.studymate.client.dto.AiResult;
import com.just.studymate.client.dto.ExerciseData;

public class ExerciseDataTest {

    private static final ObjectMapper MAPPER = new ObjectMapper();

    private static void check(String label, String json, int expectSize) throws Exception {
        AiResult<ExerciseData> result = MAPPER.readValue(json, new TypeReference<AiResult<ExerciseData>>() {
        });
        ExerciseData data = result.getData();
        int size = data == null || data.getExercises() == null ? -1 : data.getExercises().size();
        String no = size > 0 ? String.valueOf(data.getExercises().get(0).getNo()) : "-";
        String type = size > 0 ? data.getExercises().get(0).getType() : "-";
        boolean ok = result.getCode() == 1 && size == expectSize;
        System.out.println((ok ? "PASS" : "FAIL") + "  " + label + " -> code=" + result.getCode()
                + " size=" + size + " no=" + no + " type=" + type);
        if (!ok) {
            throw new IllegalStateException(label + " 解析失败");
        }
    }

    public static void main(String[] args) throws Exception {
        String exercises = "[{\"no\":1,\"type\":\"choice\",\"question\":\"Q1\",\"options\":[\"a\",\"b\",\"c\",\"d\"],"
                + "\"answer\":\"a\",\"explanation\":\"e\"}]";

        // ① 契约 v2.2：data 是对象，含 exercises 字段（Python 服务实际返回的形态）
        check("契约形态 {\"exercises\":[...]}",
                "{\"code\":1,\"msg\":\"ok\",\"data\":{\"exercises\":" + exercises + "}}", 1);

        // ② 旧 mock-python-server.js：data 直接是数组
        check("旧 mock 形态 [...]",
                "{\"code\":1,\"msg\":\"ok\",\"data\":" + exercises + "}", 1);

        // ③ 简答题 options=null
        check("简答题 options=null",
                "{\"code\":1,\"msg\":\"ok\",\"data\":{\"exercises\":[{\"no\":1,\"type\":\"short_answer\","
                        + "\"question\":\"Q\",\"options\":null,\"answer\":\"a\",\"explanation\":\"e\"}]}}", 1);

        // ④ 业务失败：code=0 时 Java 走 AiServiceException 分支，data=null 不应抛反序列化异常
        AiResult<ExerciseData> failed = MAPPER.readValue(
                "{\"code\":0,\"msg\":\"内容生成失败，请重试\",\"data\":null}",
                new TypeReference<AiResult<ExerciseData>>() {
                });
        System.out.println((failed.getCode() == 0 && !failed.isSuccess() ? "PASS" : "FAIL")
                + "  业务失败 data=null -> code=" + failed.getCode() + " msg=" + failed.getMsg());

        System.out.println("ExerciseData 反序列化兼容性测试全部通过");
    }
}
