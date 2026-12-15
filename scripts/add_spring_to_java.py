#!/usr/bin/env python3
"""Append the complete Spring track to java_practice: lessons, code, Top-50 interview.

Idempotent: if curriculum.json already contains 'Spring Boot project', does nothing.
Spring topics continue numbering after the existing Java lessons.
"""
import json, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import upgrade_practice_repos as G  # lesson_md + slug reuse

JAVA = Path("/workspaces/targets/java_practice")

SPRING = [
("Spring ecosystem and Spring Boot overview",
 "Spring Framework is the DI/AOP foundation; Spring Boot adds opinionated auto-configuration, starters and an embedded server so you run a production app with one main() and one jar.",
 "Teams replacing months of XML config with a Boot app that deploys as a single Docker image.",
 """// Spring Boot entry point (Spring Boot 3.x, Java 17+)
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication  // = @Configuration + @EnableAutoConfiguration + component scan
class ShopApplication {
    public static void main(String[] args) {
        SpringApplication.run(ShopApplication.class, args); // embedded Tomcat, port 8080
    }
}"""),
("Dependency injection and the IoC container",
 "The ApplicationContext creates and wires beans; constructor injection is preferred because dependencies are explicit, mandatory and testable without reflection.",
 "A pricing service whose discount engine is swapped in tests without touching production objects.",
 """import org.springframework.stereotype.Service;

@Service
class PricingService {
    private final DiscountPolicy policy; // constructor injection (preferred)
    PricingService(DiscountPolicy policy) { this.policy = policy; }
    int price(int mrpCents) { return policy.discounted(mrpCents); }
}"""),
("Bean scopes, lifecycle and stereotypes",
 "@Component/@Service/@Repository/@Controller mark beans; singleton is default, prototype/request/session exist; lifecycle callbacks (@PostConstruct/@PreDestroy) bracket initialisation and shutdown.",
 "Request-scoped cart state that cannot leak between concurrent shoppers.",
 """import jakarta.annotation.PostConstruct;
import org.springframework.stereotype.Component;
import org.springframework.context.annotation.Scope;

@Component @Scope("request") // one instance per HTTP request
class CartSession {
    @PostConstruct void init() { /* load cart for current user */ }
}"""),
("Configuration: properties, profiles and @ConfigurationProperties",
 "Externalised config via application.{properties,yml} + profiles (dev/prod), bound to typed @ConfigurationProperties — secrets come from the environment, never from git.",
 "The same jar promoted dev→prod by changing SPRING_PROFILES_ACTIVE and env vars only.",
 """import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "billing") // binds billing.* in application.yml
record BillingProps(String currency, int retryMax, boolean sandbox) {}"""),
("Spring Boot auto-configuration and starters",
 "Starters (spring-boot-starter-web/-data-jpa/-security) bring transitive deps; auto-configuration conditionally creates beans only when you have not defined your own (@ConditionalOnMissingBean).",
 "A REST API with JPA, security and validation working from four starter lines.",
 """<dependency> <!-- pom.xml snippet -->
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-web</artifactId>
</dependency>
<!-- starter-web = Spring MVC + embedded Tomcat + Jackson JSON, auto-configured -->"""),
("Spring MVC REST controllers",
 "@RestController = @Controller + @ResponseBody; handler mappings are declared with @GetMapping/@PostMapping and parameters bound with @PathVariable/@RequestParam/@RequestBody.",
 "Product catalogue APIs consumed by web, mobile and partner integrations identically.",
 """import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController @RequestMapping("/api/products")
class ProductController {
    @GetMapping("/{id}")
    ResponseEntity<Product> byId(@PathVariable long id) {
        return ResponseEntity.ok(new Product(id, "Widget"));
    }
}"""),
("Validation and uniform error handling",
 "Bean Validation (@Valid, @NotBlank, @Positive) rejects bad input at the boundary; a @RestControllerAdvice translates exceptions into one consistent error shape (Spring 6: ProblemDetail, RFC 7807).",
 "Clients handling every 4xx/5xx through one parser instead of scraping messages.",
 """import jakarta.validation.constraints.*;
import org.springframework.http.ProblemDetail;
import org.springframework.web.bind.annotation.*;

record CreateOrder(@NotBlank String sku, @Positive int qty) {}

@RestControllerAdvice
class ApiErrors {
    @ExceptionHandler(IllegalArgumentException.class)
    ProblemDetail bad(IllegalArgumentException e) {
        return ProblemDetail.forStatusAndDetail(400, e.getMessage());
    }
}"""),
("Spring Data JPA repositories",
 "JpaRepository/CrudRepository give save/find/delete/paging for free; derived query methods (findByStatusAndDueBefore) and @Query cover custom cases without boilerplate DAO code.",
 "Admin search screens filtering thousands of orders by status and date range.",
 """import org.springframework.data.jpa.repository.JpaRepository;
import java.time.LocalDate; import java.util.List;

interface OrderRepository extends JpaRepository<Order, Long> {
    List<Order> findByStatusAndDueDateBefore(String status, LocalDate date); // derived query
}"""),
("JPA entities, transactions and the N+1 problem",
 "@Entity/@Id/@OneToMany model the domain; @Transactional bounds work atomically; lazy loading + the N+1 selects problem is fixed with JOIN FETCH/entity graphs — measured, not guessed.",
 "An invoice list page that went from 1+N queries to 1 by fetching line items eagerly for that screen.",
 """import jakarta.persistence.*;

@Entity class Order {
    @Id @GeneratedValue Long id;
    @OneToMany(fetch = FetchType.LAZY, mappedBy = "order") java.util.List<Line> lines;
}
// Service method: @Transactional(readOnly = true) + JOIN FETCH to avoid N+1"""),
("Spring JDBC JdbcTemplate vs JPA, choosing rightly",
 "JdbcTemplate gives explicit SQL control (batch, streaming, vendor SQL) with row mapping and injection-safe parameters; JPA wins for entity-centric CRUD. Many production systems use both deliberately.",
 "A bulk import using JdbcTemplate batch updates while screens use JPA repositories.",
 """import org.springframework.jdbc.core.JdbcTemplate;

class Importer {
    private final JdbcTemplate jdbc;
    Importer(JdbcTemplate jdbc) { this.jdbc = jdbc; }
    void load(java.util.List<Object[]> rows) {
        jdbc.batchUpdate("INSERT INTO events(kind, n) VALUES (?, ?)", rows); // parameterised = injection-safe
    }
}"""),
("Spring Security: filter chain, authN and authZ",
 "SecurityFilterChain beans order authentication filters; URL rules + method security (@PreAuthorize) enforce authorisation; passwords are hashed with BCrypt — never stored reversibly.",
 "An admin API where USER tokens are rejected at both the URL and method layers (defence in depth).",
 """import org.springframework.context.annotation.Bean;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.web.SecurityFilterChain;

@Bean SecurityFilterChain chain(HttpSecurity http) throws Exception {
    return http.authorizeHttpRequests(a -> a
        .requestMatchers("/api/public/**").permitAll()
        .anyRequest().authenticated())
        .oauth2ResourceServer(o -> o.jwt())   // stateless JWT also accepted
        .build();
}"""),
("JWT and OAuth2 resource servers",
 "Stateless JWT access tokens validated against an issuer (JWKS), short expiry + refresh rotation; the resource server never stores sessions — identity is derived per-request from verified claims.",
 "Mobile clients whose tokens survive app restarts and load-balanced deploys without sticky sessions.",
 """// Claims you validate on every request (via the resource-server JWT decoder):
//   iss (trusted issuer), aud, exp (short-lived), sub (user id), roles/scopes
// Rules: verify signature + expiry + issuer; authorise from claims on the
// SERVER side; never trust a user id supplied in a request body."""),
("Spring AOP and cross-cutting concerns",
 "Aspects (@Aspect, @Around/@Before/@After) intercept method calls for logging, metrics and transactions without polluting business code; proxy-based — self-invocation bypasses advice, a classic interview trap.",
 "Request timing + audit logging across 200 endpoints from one aspect.",
 """import org.aspectj.lang.ProceedingJoinPoint;
import org.aspectj.lang.annotation.*;
import org.springframework.stereotype.Component;

@Aspect @Component
class TimingAspect {
    @Around("execution(* com.shop..*Service.*(..))")
    Object time(ProceedingJoinPoint p) throws Throwable {
        long t0 = System.nanoTime();
        try { return p.proceed(); }
        finally { System.out.println(p.getSignature() + " " + (System.nanoTime()-t0)/1_000_000 + "ms"); }
    }
}"""),
("Testing Spring Boot: slices, MockMvc and Testcontainers",
 "@SpringBootTest for full context, @WebMvcTest/@DataJpaTest slices for speed, MockMvc for HTTP-level assertions, Testcontainers for a real database — mirrors how much context the code actually needs.",
 "A 40-second suite where security rules are proven with MockMvc and SQL with a real Postgres container.",
 """import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.web.servlet.MockMvc;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest @AutoConfigureMockMvc
class ApiIT {
    private final MockMvc mvc;
    ApiIT(MockMvc mvc) { this.mvc = mvc; } // constructor injection into tests
    @org.junit.jupiter.api.Test void healthIsUp() throws Exception {
        mvc.perform(get("/actuator/health")).andExpect(status().isOk());
    }
}"""),
("Actuator: health, metrics and observability",
 "spring-boot-starter-actuator exposes /actuator/health (liveness/readiness groups), info, metrics and Prometheus endpoints — readiness gates traffic during deploys, liveness restarts wedged pods.",
 "Kubernetes rolling a release only when readiness passes; probes flip off when the DB is down.",
 """# application.yml
# management:
#   endpoints: { web: { exposure: { include: health,info,metrics,prometheus } } }
#   endpoint:  { health: { probes: { enabled: true } } }   # /health/liveness /health/readiness"""),
("Caching with Spring Cache abstraction",
 "@Cacheable/@CacheEvict/@CachePut over a CacheManager (Caffeine in-process, Redis shared) removes repeated DB work; cache keys, TTLs and eviction on writes are where correctness lives.",
 "Product pages served from Redis with a 60s TTL, evicted instantly on price edits.",
 """import org.springframework.cache.annotation.*;

@Service class Catalog {
    @Cacheable(cacheNames = "products", key = "#id")
    Product byId(long id) { return loadFromDb(id); }
    @CacheEvict(cacheNames = "products", key = "#p.id")
    void save(Product p) { /* write, then evict */ }
}"""),
("Async execution and scheduling",
 "@Async (via a TaskExecutor) offloads work off request threads; @Scheduled/@EnableScheduling runs cron/fixed-delay jobs — with timeouts and idempotent job bodies, because schedulers retry nothing for you.",
 "Nightly invoice generation that survives a restart mid-batch without duplicates.",
 """import org.springframework.scheduling.annotation.*;

@Service class Jobs {
    @Async("ioExecutor") void emailReceipt(String to) { /* send off request thread */ }
    @Scheduled(cron = "0 0 2 * * *") void nightlyReconcile() { /* idempotent batch */ }
}"""),
("Messaging: Kafka and Rabbit with Spring",
 "KafkaTemplate/@KafkaListener and RabbitTemplate/@RabbitListener give producer/consumer APIs with retries, DLQ and idempotent consumers; schema/contract discipline belongs in the messages themselves.",
 "Order events fanning out to billing and search, poison messages quarantined to a DLQ for inspection.",
 """import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Component;

@Component class BillingConsumer {
    @KafkaListener(topics = "orders.created", groupId = "billing")
    void on(OrderCreatedEvent e) { /* idempotent: dedupe on event id */ }
}"""),
("Spring Cloud: config, discovery, gateway, resilience",
 "Externalised-config server, service discovery (Eureka), API gateway routing, client load-balancing and Resilience4j circuit breakers compose microservices without each service reinventing them.",
 "Twelve services sharing config/secrets patterns and degrading gracefully when payments is down.",
 """# gateway route sketch (Spring Cloud Gateway, application.yml):
# spring.cloud.gateway.routes:
#   - id: orders
#     uri: lb://ORDERS-SERVICE
#     predicates: [ Path=/api/orders/** ]
# Resilience4j: circuitBreaker + retry + bulkhead per downstream client."""),
("Spring Boot 3 baseline: Jakarta EE, Java 17+, virtual threads and native image",
 "Boot 3 requires Java 17, uses jakarta.* (not javax.*), Spring Framework 6 — and can run request-per-virtual-thread (spring.threads.virtual.enabled) or compile to GraalVM native images for fast cold starts.",
 "A serverless-facing service starting in 200ms as a native binary instead of 8s on the JVM.",
 """# application.properties
# spring.threads.virtual.enabled=true   # Tomcat thread-per-request -> virtual threads (Java 21)
# Native build:  ./mvnw -Pnative native:compile   (GraalVM; verify reflection config!)"""),
("Production deployment of Spring Boot services",
 "12-factor packaging: java -jar or layered Docker images, config entirely from env, graceful shutdown (server.shutdown=graceful), readiness/liveness probes, and rollback by image digest.",
 "Blue/green deploys where in-flight requests drain and readiness flips only when truly ready.",
 """FROM eclipse-temurin:17-jre
WORKDIR /app
COPY target/*.jar app.jar
EXPOSE 8080
ENTRYPOINT ["java","-jar","app.jar"]  # env: SPRING_PROFILES_ACTIVE=prod, PORT handled by Boot"""),
("API design with Spring: versioning, idempotency, pagination",
 "Version by URL/media type with a deprecation sunset; accept Idempotency-Key on unsafe POSTs; cursor/pageable responses are Page<T> contracts mobile fleets tolerate for months.",
 "A payments API whose clients retry safely after network drops — no double charges.",
 """// Idempotency sketch: store (key -> response) with a unique constraint;
// on replay of the same key return the stored response instead of re-executing.
// Pagination contract: Page<Product> via Pageable (page,size,sort) or cursor tokens."""),
("Capstone: complete Spring Boot service end to end",
 "Assemble the whole track: Boot API + JPA + Security(JWT) + validation/errors + cache + tests (MockMvc/Testcontainers) + actuator probes in Docker — the same shape as a real production service skeleton.",
 "A portfolio service an interviewer can clone, run and review in ten minutes.",
 """// Capstone checklist (wire these in the project):
//  - REST controllers + Bean Validation + @RestControllerAdvice (ProblemDetail)
//  - Spring Data JPA + migrations (Flyway) + DTOs (never expose entities)
//  - SecurityFilterChain: public catalogue, JWT-authenticated writes, BCrypt/OAuth2
//  - @Cacheable reads, @Transactional writes, Kafka event on order-created
//  - Tests: @WebMvcTest security rules, @DataJpaTest queries, Testcontainers checkout flow
//  - Actuator readiness/liveness + Dockerfile + README runbook"""),
]

def spring_interview(start_idx):
    qs = []
    for i, (t, expl, real, code) in enumerate(SPRING, 1):
        qs.append((f"Concept — {t}", f"What is {t} and when do you use it in Spring Boot?",
                   f"{expl} In practice: {real}", None))
        qs.append((f"Code — {t}", f"Show the idiomatic Spring code for {t}. What does each annotation/call do?",
                   f"{expl} Key point an interviewer checks: you can explain every annotation and what breaks without it. Real use: {real}", code))
    scen = []
    for t, expl, real, code in SPRING:
        scen.append((f"Scenario — {t}",
            f"In production, {t} misbehaves (slow, failing, or insecure). How do you diagnose and fix it?",
            f"Diagnose in order: reproduce → check the classic trap for this topic → guard → regression test. Context: {expl} Real-world anchor: {real}",
            None))
    concept, code_qs = qs[0::2], qs[1::2]
    ordered, idx = [], 0
    while len(ordered) < 50:
        progressed = False
        for pool in (concept, code_qs, scen):
            if idx < len(pool) and len(ordered) < 50:
                ordered.append(pool[idx]); progressed = True
        idx += 1
        if not progressed: break
    out = ["# Top 50 Spring Interview Questions — Java Practice (Spring Track)\n",
      "> Actual Spring Framework / Spring Boot interview questions with answers and code, "
      "built from the Spring lessons in this repo (lessons 21+). Core-Java Top-50 lives in INTERVIEW_QUESTIONS.md.\n",
      "## How to revise\nCover the answer, answer aloud, type the code from memory, then compare.\n"]
    for n, (cat, q, a, code) in enumerate(ordered[:50], 1):
        out.append(f"## {cat}\n\n### Q{n}. {q}\n\n**Answer:** {a}\n")
        if code: out.append(f"```java\n{code.strip()}\n```\n")
        out.append("**Revision tip:** name the annotations, name the trap, name the fix.\n")
    out.append("\n## Rapid-fire revision table\n\n| # | Topic | 10-second hook |\n|---|---|---|\n")
    for n, (cat, q, a, _c) in enumerate(ordered[:50], 1):
        out.append(f"| {n} | {cat} | {a.split('.')[0][:110]} |\n")
    out.append("\n## Spring traps interviewers love\n"
      "| Trap | Truth |\n|---|---|\n"
      "| Field injection is fine | Constructor injection wins: explicit, final, testable |\n"
      "| @Transactional on a private/self-called method works | Proxies intercept entry-point calls only — self-invocation bypasses AOP |\n"
      "| LAZY relations are always safe | Lazy outside a transaction/session throws LazyInitializationException |\n"
      "| JWT in localStorage is safe | XSS-stealable; prefer httpOnly cookies/short-lived tokens + CSRF care |\n"
      "| Boot 'just works' so config doesn't matter | Auto-config backs off only when YOUR bean exists; env/profile wiring still bites |\n"
      "| javax.* imports in Boot 3 | Boot 3 = Jakarta EE: jakarta.* packages |\n")
    return "".join(out)

def main():
    cj_path = JAVA / "curriculum.json"
    meta = json.loads(cj_path.read_text())
    if any("Spring Boot project" in t["title"] for t in meta["topics"]):
        print("spring track already present"); return
    start = len(meta["topics"]) + 1
    new_meta = []
    for off, (t, expl, real, code) in enumerate(SPRING):
        idx = start + off
        folder = f"{idx:02d}-{G.slug(t)}"
        d = JAVA / "lessons" / folder
        d.mkdir(parents=True, exist_ok=True)
        fname = f"Lesson{idx:02d}.java"
        (d / "README.md").write_text(G.lesson_md(idx, t, expl, real, meta.get("title", "Java Practice"), "java"))
        (d / fname).write_text(code.strip() + "\n")
        entry = {"index": idx, "title": t, "folder": folder, "code": fname,
                 "explanation": expl, "real_world": real}
        meta["topics"].append(entry); new_meta.append(entry)
    cj_path.write_text(json.dumps(meta, indent=2))
    # README: Spring section with topic table + interview link (before License)
    readme = JAVA / "README.md"; txt = readme.read_text()
    rows = "\n".join(f"| {t['index']} | [{t['title']}](lessons/{t['folder']}/README.md) | [code](lessons/{t['folder']}/{t['code']}) | {t['real_world']} |" for t in new_meta)
    checks = "\n".join(f"- [ ] {t['index']:02d}. {t['title']}" for t in new_meta)
    block = ("## 🍃 Spring Framework & Spring Boot — complete track\n\n"
      "The lessons above teach core Java; this track teaches the framework most Java jobs actually use — "
      "Spring Framework, Spring Boot, Spring MVC, Spring Data/JPA, Security/JWT, AOP, Cloud, testing and deployment. "
      "Each lesson: detailed doc, real Spring code, 5-part practice assignment, real-world scenario.\n\n"
      "| # | Topic | Code | Real-world scenario |\n|---|---|---|---|\n" + rows +
      "\n\n🎯 Spring interview prep: [SPRING_INTERVIEW_QUESTIONS.md](SPRING_INTERVIEW_QUESTIONS.md) — Top-50 Spring Q&A with code + rapid-fire table.\n\n"
      "### Spring checklist\n" + checks + "\n\n")
    if "Spring Framework & Spring Boot — complete track" not in txt:
        txt = txt.replace("## License", block + "## License", 1) if "## License" in txt else txt + "\n" + block
        readme.write_text(txt)
    (JAVA / "SPRING_INTERVIEW_QUESTIONS.md").write_text(spring_interview(start))
    (JAVA / "tests").mkdir(exist_ok=True)
    (JAVA / "tests" / "test_spring_track.py").write_text(
      '"""Spring track contract: >=20 Spring lessons + exactly 50 Spring interview Qs."""\n'
      'import json\nfrom pathlib import Path\nROOT = Path(__file__).resolve().parent.parent\n\n'
      'def test_spring_lessons_present():\n'
      '    data = json.loads((ROOT / "curriculum.json").read_text())\n'
      '    spring = [t for t in data["topics"] if t["index"] >= 21]  # Spring track continues the Java lessons\n'
      '    assert len(spring) >= 20\n'
      '    for t in spring:\n'
      '        d = ROOT / "lessons" / t["folder"]\n'
      '        assert (d / "README.md").is_file() and (d / t["code"]).stat().st_size > 50\n\n'
      'def test_spring_interview_50():\n'
      '    text = (ROOT / "SPRING_INTERVIEW_QUESTIONS.md").read_text()\n'
      '    assert text.count("### Q") == 50 and text.count("**Answer:**") == 50\n')
    print(f"added {len(new_meta)} spring lessons (#{start}+), total topics now {len(meta['topics'])}")

if __name__ == "__main__":
    main()
