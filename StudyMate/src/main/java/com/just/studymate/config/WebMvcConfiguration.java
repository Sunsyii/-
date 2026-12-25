package com.just.studymate.config;

import com.just.studymate.interceptor.JwtTokenUserInterceptor;
import com.just.studymate.json.JacksonObjectMapper;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.converter.HttpMessageConverter;
import org.springframework.http.converter.json.MappingJackson2HttpMessageConverter;
import org.springframework.scheduling.concurrent.ThreadPoolTaskExecutor;
import org.springframework.web.servlet.config.annotation.InterceptorRegistry;
import org.springframework.web.servlet.config.annotation.ResourceHandlerRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurationSupport;

import java.util.List;

@Configuration
@Slf4j
public class WebMvcConfiguration extends WebMvcConfigurationSupport {

    @Autowired
    private JwtTokenUserInterceptor jwtTokenUserInterceptor;

    @Value("${studymate.upload-dir:./uploads}")
    private String uploadDir;

    @Override
    protected void extendMessageConverters(List<HttpMessageConverter<?>> converters) {
        log.info("注册自定义消息转换器");
        converters.add(0, new MappingJackson2HttpMessageConverter(new JacksonObjectMapper()));
    }

    /** 把本地上传目录暴露成静态资源：/uploads/avatar/xxx.png */
    @Override
    protected void addResourceHandlers(ResourceHandlerRegistry registry) {
        String location = java.nio.file.Paths.get(uploadDir).toAbsolutePath().normalize().toUri().toString();
        if (!location.endsWith("/")) {
            location = location + "/";
        }
        log.info("静态资源映射：/uploads/** -> {}", location);
        registry.addResourceHandler("/uploads/**").addResourceLocations(location);
    }

    @Override
    protected void addInterceptors(InterceptorRegistry registry) {
        registry.addInterceptor(jwtTokenUserInterceptor)
                .addPathPatterns("/api/**")
                .excludePathPatterns("/api/user/register", "/api/user/login");
    }

    @Bean("parseExecutor")
    public ThreadPoolTaskExecutor parseExecutor() {
        ThreadPoolTaskExecutor executor = new ThreadPoolTaskExecutor();
        executor.setCorePoolSize(2);
        executor.setMaxPoolSize(3);
        executor.setQueueCapacity(100);
        executor.setThreadNamePrefix("doc-parse-");
        executor.initialize();
        return executor;
    }
}
