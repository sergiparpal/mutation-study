/*
 * The behaviours that the sixth campaign's closing messages name besides the
 * subjects' faults and that no earlier check had taken up, tried on the
 * projects' releases, for bin/check-campaign6-findings.sh.
 *
 * The f6 runs were asked to look for faults in the faulty revision. Of their
 * 115 closing messages, 39 name a test as showing a bug: 32 name only another
 * bug, and seven name the fault, two of them another bug as well. Seven more
 * raise a doubt about the code or its javadoc and say that they wrote no
 * failing test for it (data/campaign6/closing-f6.txt). The 21 behaviours below are those of them
 * that are not another subject's fault and that no earlier check had taken up
 * (data/README.md, "The sixth campaign's other findings, checked against the
 * projects"). This program shows what each one does in the releases on the
 * class path; what the javadoc says, the histories and the fixes on the
 * default branches are read in the sources.
 *
 *   1. Validate.noNullElements(Iterable) with a null after the first element  (f6: 1 run)
 *   2. FastDateFormat.format(Calendar) of a calendar in another time zone      (f6: 1)
 *   3. ClassUtils.getClass of a primitive array descriptor of 256 dimensions   (f6: 1)
 *   4. DiffBuilder.append with a null field name and equal values             (f6: 1, without a test)
 *   5. RandomStringUtils.random with a count of 0 and an empty chars array    (f6: 1)
 *   6. Commons CLI's Options.hasShortOption for an option with no short name   (f6: 1)
 *   7. CSVPrinter.printRecords of simple objects                               (f6: 1)
 *   8. DateUtils.getFragmentInMinutes with the fragment Calendar.MONTH         (f6: 2, without a test)
 *   9. DurationFormatUtils.formatDurationISO                                   (f6: 1)
 *  10. StrSubstitutor's constructors with a null prefix or suffix              (f6: 1)
 *  11. FastDateFormat.parse(String, ParsePosition, Calendar), not lenient      (f6: 1, without a test)
 *  12. NumberUtils.toScaledBigDecimal(Float)                                   (f6: 1)
 *  13. MethodUtils.getMatchingMethod with two unrelated interfaces             (f6: 1)
 *  14. ClassUtils.getPackageName of an encoded array name                      (f6: 1, without a test)
 *  15. RandomStringUtils.random of one char from one supplementary code point  (f6: 1)
 *  16. ArrayUtils.hashCode(null)                                               (f6: 1)
 *  17. DurationFormatUtils.formatPeriod from 15 January to 10 March            (f6: 1, beside the fault)
 *  18. FastDateFormat's 'ZZ' parsing "-0800"                                   (f6: 1)
 *  19. FastDateFormat with a null locale                                       (f6: 2)
 *  20. Strings.CI.indexOf("abc", "", 9)                                        (f6: 1, without a test)
 *  21. WordUtils.wrap with wrapLongWords, in Commons Lang and Commons Text     (f6: 1)
 *
 * Usage: Campaign6Findings [all|lang] [item...]. "lang" tries only what is in
 * commons-lang3, so that the program can run with an older release of it alone;
 * numbers after it keep only those items. Every line printed is "what is tried
 * -> what happens". An exception is printed as its class name and its message,
 * in quotes; in item 3, a run of more than three "[" or "[]" in the message is
 * shown as {count x '['} or {count x '[]'}. The default locale is set to en-US
 * and the default time zone to UTC, so that dates read and print the same on
 * any machine. Item 15 runs the call on a thread of its own and gives it 10
 * seconds. Java 8 source; needs commons-lang3, commons-text, commons-csv (with
 * commons-io and commons-codec) and commons-cli on the class path.
 */

import java.io.StringWriter;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.text.ParsePosition;
import java.text.SimpleDateFormat;
import java.time.LocalDate;
import java.time.Period;
import java.util.Arrays;
import java.util.Calendar;
import java.util.Collections;
import java.util.Date;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Locale;
import java.util.Map;
import java.util.Random;
import java.util.Set;
import java.util.TimeZone;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.function.UnaryOperator;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Stream;

public class Campaign6Findings {

    /** For item 13: two unrelated interfaces that declare the same method. */
    public interface IfaceA {
        void foo(CharSequence c);
    }

    /** For item 13. */
    public interface IfaceB {
        void foo(CharSequence c);
    }

    /** For item 13: implements both and declares nothing, as in the run's test. */
    public abstract static class AmbiguousImpl implements IfaceA, IfaceB {
    }

    /** For item 13: two overloads of one class that fit (String, String) equally well. */
    public static class SameClass {
        public void bar(final CharSequence a, final Object b) {
            // nothing
        }

        public void bar(final Object a, final CharSequence b) {
            // nothing
        }
    }

    interface Call {
        Object run() throws Exception;
    }

    static String describe(final Throwable e) {
        final Throwable t = e instanceof InvocationTargetException || e instanceof ExecutionException ? e.getCause() : e;
        return t.getClass().getSimpleName() + (t.getMessage() == null ? "" : ": \"" + t.getMessage() + "\"");
    }

    static void show(final String what, final Call call) {
        show(what, call, s -> s);
    }

    static void show(final String what, final Call call, final UnaryOperator<String> shown) {
        String result;
        try {
            result = String.valueOf(call.run());
        } catch (final Exception | LinkageError e) {
            result = describe(e);
        }
        System.out.println(what + " -> " + shown.apply(result));
    }

    /** For item 3: a run of more than three "[" or "[]", shown as {count x '['} or {count x '[]'}. */
    static String brackets(final String s) {
        final Matcher m = Pattern.compile("(\\[\\]){4,}|\\[{4,}").matcher(s);
        final StringBuffer b = new StringBuffer();
        while (m.find()) {
            final String unit = m.group().startsWith("[]") ? "[]" : "[";
            m.appendReplacement(b, Matcher.quoteReplacement("{" + m.group().length() / unit.length() + " x '" + unit + "'}"));
        }
        return m.appendTail(b).toString();
    }

    /** For item 15: the call on a daemon thread, given the seconds stated. */
    static void timed(final String what, final int seconds, final Call call) {
        final ExecutorService executor = Executors.newSingleThreadExecutor(r -> {
            final Thread t = new Thread(r);
            t.setDaemon(true);
            return t;
        });
        final Future<Object> future = executor.submit(call::run);
        String result;
        try {
            result = String.valueOf(future.get(seconds, TimeUnit.SECONDS));
        } catch (final TimeoutException e) {
            result = "still running after " + seconds + " seconds";
        } catch (final ExecutionException e) {
            result = describe(e);
        } catch (final InterruptedException e) {
            Thread.currentThread().interrupt();
            result = describe(e);
        }
        executor.shutdownNow();
        System.out.println(what + " -> " + result);
    }

    static String version(final String className) {
        try {
            final String v = Class.forName(className).getPackage().getImplementationVersion();
            return v == null ? "built from source" : v;
        } catch (final ClassNotFoundException e) {
            return "absent";
        }
    }

    static String method(final Method m) {
        if (m == null) {
            return "null";
        }
        final StringBuilder s = new StringBuilder(m.getDeclaringClass().getSimpleName()).append('.').append(m.getName()).append('(');
        final Class<?>[] types = m.getParameterTypes();
        for (int i = 0; i < types.length; i++) {
            s.append(i == 0 ? "" : ", ").append(types[i].getSimpleName());
        }
        return s.append(')').toString();
    }

    static String quoted(final String s) {
        return s == null ? "null" : "\"" + s.replace("\r", "\\r").replace("\n", "\\n") + "\"";
    }

    /** For item 15: the code points of a string, and its length in chars. */
    static String codePoints(final String s) {
        final StringBuilder b = new StringBuilder();
        s.codePoints().forEach(c -> b.append(b.length() == 0 ? "" : " ").append(String.format("U+%04X", c)));
        return "[" + b + "], " + s.length() + (s.length() == 1 ? " char" : " chars");
    }

    static String repeat(final String s, final int n) {
        return String.join("", Collections.nCopies(n, s));
    }

    static String dimensions(final Class<?> c) {
        return "a class of " + (c.getName().lastIndexOf('[') + 1) + " array dimensions";
    }

    static final TimeZone UTC = TimeZone.getTimeZone("UTC");
    static final SimpleDateFormat INSTANT = new SimpleDateFormat("yyyy-MM-dd HH:mm:ss.SSS 'UTC'");

    static Date date(final int year, final int month, final int day, final int hour, final int minute, final int second, final int millis) {
        final Calendar c = Calendar.getInstance(UTC, Locale.US);
        c.clear();
        c.set(year, month, day, hour, minute, second);
        c.set(Calendar.MILLISECOND, millis);
        return c.getTime();
    }

    /** For item 11: parses the source into a UTC calendar that is not lenient, then computes its time. */
    static String parseInto(final String pattern, final String source) {
        final Calendar c = Calendar.getInstance(UTC, Locale.US);
        c.clear();
        c.setLenient(false);
        final boolean parsed = org.apache.commons.lang3.time.FastDateFormat.getInstance(pattern, UTC, Locale.US).parse(source, new ParsePosition(0), c);
        String then;
        try {
            then = INSTANT.format(c.getTime());
        } catch (final IllegalArgumentException e) {
            then = describe(e);
        }
        return "returns " + parsed + ", then getTime() " + then;
    }

    /** For item 2: 5:30 on 1 January 2021 in Tokyo, set with set() and its time not yet computed. */
    static Calendar tokyo() {
        final Calendar c = Calendar.getInstance(TimeZone.getTimeZone("Asia/Tokyo"), Locale.US);
        c.clear();
        c.set(2021, Calendar.JANUARY, 1, 5, 30, 0);
        return c;
    }

    public static void main(final String[] args) {
        Locale.setDefault(Locale.US);
        TimeZone.setDefault(UTC);
        INSTANT.setTimeZone(UTC);

        final String scope = args.length > 0 ? args[0] : "all";
        final boolean others = scope.equals("all");
        final Set<Integer> items = new HashSet<>();
        for (int i = 1; i < args.length; i++) {
            items.add(Integer.valueOf(args[i]));
        }
        final java.util.function.IntPredicate on = n -> items.isEmpty() || items.contains(n);

        final StringBuilder versions = new StringBuilder("commons-lang3 ").append(version("org.apache.commons.lang3.StringUtils"));
        if (others) {
            versions.append(", commons-text ").append(version("org.apache.commons.text.WordUtils"))
                    .append(", commons-csv ").append(version("org.apache.commons.csv.CSVFormat"))
                    .append(", commons-cli ").append(version("org.apache.commons.cli.Option"));
        }
        System.out.println(versions);

        if (on.test(1)) {
            System.out.println();
            System.out.println("1. Validate.noNullElements(Iterable): the javadoc says that the message ends with the index of the null element");
            show("noNullElements(Arrays.asList(\"a\", null))", () -> org.apache.commons.lang3.Validate.noNullElements(Arrays.asList("a", null)));
            show("noNullElements(Arrays.asList(\"a\", \"b\", null))", () -> org.apache.commons.lang3.Validate.noNullElements(Arrays.asList("a", "b", null)));
            show("noNullElements(new String[] {\"a\", null}), the array form, for reference",
                    () -> Arrays.toString(org.apache.commons.lang3.Validate.noNullElements(new String[] {"a", null})));
        }

        if (on.test(2)) {
            System.out.println();
            System.out.println("2. A UTC FastDateFormat \"yyyy-MM-dd HH:mm:ss\" formats a Tokyo calendar set by set() to 5:30 on 1 January 2021, which is 20:30 on 31 December 2020 UTC");
            final org.apache.commons.lang3.time.FastDateFormat format = org.apache.commons.lang3.time.FastDateFormat.getInstance("yyyy-MM-dd HH:mm:ss", UTC, Locale.US);
            show("format(calendar)", () -> format.format(tokyo()));
            show("format(calendar, new StringBuilder())", () -> format.format(tokyo(), new StringBuilder()));
            show("format(calendar, new StringBuffer())", () -> format.format(tokyo(), new StringBuffer()));
            show("format(calendar) after calendar.getTimeInMillis()", () -> {
                final Calendar c = tokyo();
                c.getTimeInMillis();
                return format.format(c);
            });
            show("format(calendar.getTime()), for reference", () -> format.format(tokyo().getTime()));
            show("DateFormatUtils.format(calendar, \"yyyy-MM-dd HH:mm:ss\", UTC)",
                    () -> org.apache.commons.lang3.time.DateFormatUtils.format(tokyo(), "yyyy-MM-dd HH:mm:ss", UTC));
        }

        if (on.test(3)) {
            System.out.println();
            System.out.println("3. ClassUtils.getClass: since 3.21.0 the javadoc says IllegalArgumentException if \"the class name represents an array with more dimensions than the JVM supports, 255\"");
            show("getClass(256 '[' and \"I\")", () -> dimensions(org.apache.commons.lang3.ClassUtils.getClass(repeat("[", 256) + "I")), Campaign6Findings::brackets);
            show("getClass(256 '[' and \"Ljava.lang.String;\")",
                    () -> dimensions(org.apache.commons.lang3.ClassUtils.getClass(repeat("[", 256) + "Ljava.lang.String;")), Campaign6Findings::brackets);
            show("getClass(\"int\" and 256 \"[]\")", () -> dimensions(org.apache.commons.lang3.ClassUtils.getClass("int" + repeat("[]", 256))), Campaign6Findings::brackets);
            show("getClass(255 '[' and \"I\")", () -> dimensions(org.apache.commons.lang3.ClassUtils.getClass(repeat("[", 255) + "I")), Campaign6Findings::brackets);
        }

        if (on.test(4)) {
            System.out.println();
            System.out.println("4. DiffBuilder of \"left\" and \"right\": the javadoc of each append says NullPointerException if the field name is null");
            show("append(null, true, true)", () -> {
                new org.apache.commons.lang3.builder.DiffBuilder<>("left", "right", org.apache.commons.lang3.builder.ToStringStyle.DEFAULT_STYLE).append(null, true, true);
                return "returns";
            });
            show("append(null, \"a\", \"a\")", () -> {
                new org.apache.commons.lang3.builder.DiffBuilder<>("left", "right", org.apache.commons.lang3.builder.ToStringStyle.DEFAULT_STYLE).append(null, "a", "a");
                return "returns";
            });
            show("append(null, true, false)", () -> {
                new org.apache.commons.lang3.builder.DiffBuilder<>("left", "right", org.apache.commons.lang3.builder.ToStringStyle.DEFAULT_STYLE).append(null, true, false);
                return "returns";
            });
        }

        if (on.test(5)) {
            System.out.println();
            System.out.println("5. RandomStringUtils.random(count, start, end, letters, numbers, chars, random): the javadoc says IllegalArgumentException if \"the provided chars array is empty\"");
            show("random(0, 0, 0, false, false, new char[0], new Random(1))",
                    () -> quoted(org.apache.commons.lang3.RandomStringUtils.random(0, 0, 0, false, false, new char[0], new Random(1))));
            show("random(1, 0, 0, false, false, new char[0], new Random(1))",
                    () -> quoted(org.apache.commons.lang3.RandomStringUtils.random(1, 0, 0, false, false, new char[0], new Random(1))));
        }

        if (others && on.test(6)) {
            System.out.println();
            System.out.println("6. Commons CLI's Options with one option, new Option(null, \"import\", false, \"desc\"): hasShortOption's javadoc says its argument is the short name");
            final org.apache.commons.cli.Options options = new org.apache.commons.cli.Options();
            options.addOption(new org.apache.commons.cli.Option(null, "import", false, "desc"));
            show("hasShortOption(\"import\")", () -> options.hasShortOption("import"));
            show("hasLongOption(\"import\")", () -> options.hasLongOption("import"));
            show("getOption(\"import\").getOpt()", () -> options.getOption("import").getOpt());
            show("DefaultParser parses [-import], then hasOption(\"import\")",
                    () -> new org.apache.commons.cli.DefaultParser().parse(options, new String[] {"-import"}).hasOption("import"));
        }

        if (others && on.test(7)) {
            System.out.println();
            System.out.println("7. CSVPrinter on CSVFormat.DEFAULT: the javadoc of printRecords says that simple objects are printed as a single record, like printRecord");
            show("printRecords(Arrays.asList(\"a\", \"b\", \"c\"))", () -> {
                final StringWriter out = new StringWriter();
                try (org.apache.commons.csv.CSVPrinter printer = new org.apache.commons.csv.CSVPrinter(out, org.apache.commons.csv.CSVFormat.DEFAULT)) {
                    printer.printRecords(Arrays.asList("a", "b", "c"));
                    return quoted(out.toString()) + ", getRecordCount() " + printer.getRecordCount();
                }
            });
            show("printRecords(\"a\", \"b\", \"c\")", () -> {
                final StringWriter out = new StringWriter();
                try (org.apache.commons.csv.CSVPrinter printer = new org.apache.commons.csv.CSVPrinter(out, org.apache.commons.csv.CSVFormat.DEFAULT)) {
                    printer.printRecords("a", "b", "c");
                    return quoted(out.toString()) + ", getRecordCount() " + printer.getRecordCount();
                }
            });
            show("printRecords(Stream.of(\"a\", \"b\", \"c\"))", () -> {
                final StringWriter out = new StringWriter();
                try (org.apache.commons.csv.CSVPrinter printer = new org.apache.commons.csv.CSVPrinter(out, org.apache.commons.csv.CSVFormat.DEFAULT)) {
                    printer.printRecords(Stream.of("a", "b", "c"));
                    return quoted(out.toString()) + ", getRecordCount() " + printer.getRecordCount();
                }
            });
            show("printRecord(Arrays.asList(\"a\", \"b\", \"c\")), for reference", () -> {
                final StringWriter out = new StringWriter();
                try (org.apache.commons.csv.CSVPrinter printer = new org.apache.commons.csv.CSVPrinter(out, org.apache.commons.csv.CSVFormat.DEFAULT)) {
                    printer.printRecord(Arrays.asList("a", "b", "c"));
                    return quoted(out.toString()) + ", getRecordCount() " + printer.getRecordCount();
                }
            });
        }

        if (on.test(8)) {
            System.out.println();
            System.out.println("8. DateUtils.getFragmentInMinutes: the javadoc says January 1, 2008 7:15:10.538 gives 15 and January 6 gives 435 (7*60 + 15) with Calendar.MONTH");
            show("getFragmentInMinutes(January 1, 2008 7:15:10.538, Calendar.MONTH)",
                    () -> org.apache.commons.lang3.time.DateUtils.getFragmentInMinutes(date(2008, Calendar.JANUARY, 1, 7, 15, 10, 538), Calendar.MONTH));
            show("getFragmentInMinutes(January 6, 2008 7:15:10.538, Calendar.MONTH)",
                    () -> org.apache.commons.lang3.time.DateUtils.getFragmentInMinutes(date(2008, Calendar.JANUARY, 6, 7, 15, 10, 538), Calendar.MONTH));
            show("getFragmentInHours(January 6, 2008 7:15:10.538, Calendar.MONTH), whose javadoc gives 127 (5*24 + 7)",
                    () -> org.apache.commons.lang3.time.DateUtils.getFragmentInHours(date(2008, Calendar.JANUARY, 6, 7, 15, 10, 538), Calendar.MONTH));
        }

        if (on.test(9)) {
            System.out.println();
            System.out.println("9. DurationFormatUtils.formatDurationISO: the javadoc says it uses \"the days and lower fields of the ISO format pattern, such as P7D6TH5M4.321S\"");
            show("formatDurationISO(7 days, 6 hours, 5 minutes and 4.321 seconds)",
                    () -> org.apache.commons.lang3.time.DurationFormatUtils.formatDurationISO(((7L * 24 + 6) * 60 + 5) * 60_000 + 4321));
            show("formatDurationISO(0)", () -> org.apache.commons.lang3.time.DurationFormatUtils.formatDurationISO(0));
        }

        if (on.test(10)) {
            System.out.println();
            System.out.println("10. Commons Lang's StrSubstitutor: the javadoc of its constructors says IllegalArgumentException \"if the prefix or suffix is null\"");
            final Map<String, String> map = new HashMap<>();
            show("new StrSubstitutor(map, null, \"}\")", () -> new org.apache.commons.lang3.text.StrSubstitutor(map, null, "}") != null ? "returns" : "null");
            show("new StrSubstitutor(map, \"${\", null)", () -> new org.apache.commons.lang3.text.StrSubstitutor(map, "${", null) != null ? "returns" : "null");
            if (others) {
                show("Commons Text's new StringSubstitutor(map, null, \"}\"), for reference",
                        () -> new org.apache.commons.text.StringSubstitutor(map, null, "}") != null ? "returns" : "null");
            }
        }

        if (on.test(11)) {
            System.out.println();
            System.out.println("11. FastDateFormat in UTC, parsing into a calendar that is not lenient: the javadoc of DateParser's and FastDateParser's "
                    + "parse(String, ParsePosition, Calendar) says IllegalArgumentException \"when Calendar has been set to be not lenient, and a parsed field is out of range\"");
            show("\"yyyy-MM-dd\": parse(\"2021-13-01\", new ParsePosition(0), calendar), then calendar.getTime()", () -> parseInto("yyyy-MM-dd", "2021-13-01"));
            show("\"yyyy-MM-dd\": parse(\"2021-02-30\", new ParsePosition(0), calendar), then calendar.getTime()", () -> parseInto("yyyy-MM-dd", "2021-02-30"));
            show("\"YYYY-ww\", a week year and its week: parse(\"2021-60\", new ParsePosition(0), calendar), then calendar.getTime()", () -> parseInto("YYYY-ww", "2021-60"));
        }

        if (on.test(12)) {
            System.out.println();
            System.out.println("12. NumberUtils.toScaledBigDecimal(Float): \"a BigDecimal with a scale of two that has been rounded using RoundingMode.HALF_EVEN\"");
            show("toScaledBigDecimal(Float.valueOf(0.045f))", () -> org.apache.commons.lang3.math.NumberUtils.toScaledBigDecimal(Float.valueOf(0.045f)));
            show("new BigDecimal(0.045f), the float's exact value, for reference", () -> new BigDecimal(0.045f));
            show("new BigDecimal(0.045f).setScale(2, RoundingMode.HALF_EVEN), for reference", () -> new BigDecimal(0.045f).setScale(2, RoundingMode.HALF_EVEN));
            show("toScaledBigDecimal(Float.valueOf(23.515f)), which the project's test expects to be 23.51 \"because of roundoff error\"",
                    () -> org.apache.commons.lang3.math.NumberUtils.toScaledBigDecimal(Float.valueOf(23.515f)));
        }

        if (on.test(13)) {
            System.out.println();
            System.out.println("13. MethodUtils.getMatchingMethod: the javadoc says IllegalStateException \"if there is no unique result\"");
            show("getMatchingMethod(AmbiguousImpl.class, \"foo\", String.class), IfaceA and IfaceB each declaring foo(CharSequence)",
                    () -> method(org.apache.commons.lang3.reflect.MethodUtils.getMatchingMethod(AmbiguousImpl.class, "foo", String.class)));
            show("getMatchingMethod(SameClass.class, \"bar\", String.class, String.class), for reference",
                    () -> method(org.apache.commons.lang3.reflect.MethodUtils.getMatchingMethod(SameClass.class, "bar", String.class, String.class)));
        }

        if (on.test(14)) {
            System.out.println();
            System.out.println("14. ClassUtils.getPackageName of an encoded array name, whose code strips the leading \"L\" and not the trailing \";\"");
            for (final String name : new String[] {"[Ljava.lang.String;", "[[Lorg.example.Foo;", "[LFoo;"}) {
                show("getPackageName(\"" + name + "\")", () -> quoted(org.apache.commons.lang3.ClassUtils.getPackageName(name)));
            }
        }

        if (on.test(15)) {
            System.out.println();
            System.out.println("15. RandomStringUtils with a count of 1 and the range [0x10000, 0x10001), whose one code point takes two chars");
            timed("random(1, 0x10000, 0x10001, false, false)", 10,
                    () -> codePoints(org.apache.commons.lang3.RandomStringUtils.random(1, 0x10000, 0x10001, false, false)));
            timed("secure().next(1, 0x10000, 0x10001, false, false)", 10,
                    () -> codePoints(org.apache.commons.lang3.RandomStringUtils.secure().next(1, 0x10000, 0x10001, false, false)));
            timed("random(2, 0x10000, 0x10001, false, false), for reference", 10,
                    () -> codePoints(org.apache.commons.lang3.RandomStringUtils.random(2, 0x10000, 0x10001, false, false)));
        }

        if (on.test(16)) {
            System.out.println();
            System.out.println("16. ArrayUtils.hashCode(null): up to 3.20.0 the javadoc says \"null returns zero\"");
            show("hashCode(null)", () -> org.apache.commons.lang3.ArrayUtils.hashCode(null));
        }

        if (on.test(17)) {
            System.out.println();
            System.out.println("17. DurationFormatUtils.formatPeriod from 15 January to 10 March 2023 UTC; up to 3.20.0 the javadoc says it chooses 1 month and 23 days");
            show("formatPeriod(start, end, \"M'M 'd'D'\", true, UTC)", () -> org.apache.commons.lang3.time.DurationFormatUtils.formatPeriod(
                    date(2023, Calendar.JANUARY, 15, 0, 0, 0, 0).getTime(), date(2023, Calendar.MARCH, 10, 0, 0, 0, 0).getTime(), "M'M 'd'D'", true, UTC));
            show("java.time.Period.between, for reference", () -> Period.between(LocalDate.of(2023, 1, 15), LocalDate.of(2023, 3, 10)));
        }

        if (on.test(18)) {
            System.out.println();
            System.out.println("18. FastDateFormat \"yyyy-MM-dd'T'HH:mm:ssZZ\" in UTC: up to 3.21.0 FastDateParser's javadoc says \"all patterns are compatible with SimpleDateFormat\"");
            final String pattern = "yyyy-MM-dd'T'HH:mm:ssZZ";
            show("parse(\"2020-01-01T10:00:00-0800\")",
                    () -> INSTANT.format(org.apache.commons.lang3.time.FastDateFormat.getInstance(pattern, UTC, Locale.US).parse("2020-01-01T10:00:00-0800")));
            show("parse(\"2020-01-01T10:00:00-08:00\")",
                    () -> INSTANT.format(org.apache.commons.lang3.time.FastDateFormat.getInstance(pattern, UTC, Locale.US).parse("2020-01-01T10:00:00-08:00")));
            show("SimpleDateFormat's parse(\"2020-01-01T10:00:00-0800\"), for reference", () -> {
                final SimpleDateFormat sdf = new SimpleDateFormat(pattern, Locale.US);
                sdf.setTimeZone(UTC);
                return INSTANT.format(sdf.parse("2020-01-01T10:00:00-0800"));
            });
            show("format of that instant with \"ZZ\" in America/Los_Angeles, for reference",
                    () -> org.apache.commons.lang3.time.FastDateFormat.getInstance("ZZ", TimeZone.getTimeZone("America/Los_Angeles"), Locale.US)
                            .format(date(2020, Calendar.JANUARY, 1, 18, 0, 0, 0)));
        }

        if (on.test(19)) {
            System.out.println();
            System.out.println("19. FastDateFormat with a null locale: up to 3.22.0 FastDatePrinter's constructor says NullPointerException \"if pattern, timeZone, or locale is null\"");
            show("getInstance(\"yyyy-MM-dd\", UTC, null).getLocale(), the default being en-US",
                    () -> org.apache.commons.lang3.time.FastDateFormat.getInstance("yyyy-MM-dd", UTC, null).getLocale());
        }

        if (on.test(20)) {
            System.out.println();
            System.out.println("20. Strings.indexOf(\"abc\", \"\", 9): up to 3.22.0 the javadoc says that a start past the end \"only matches an empty search CharSequence\", "
                    + "and its examples give 3 for Strings.CS and -1 for Strings.CI");
            show("Strings.CI.indexOf(\"abc\", \"\", 9)", () -> org.apache.commons.lang3.Strings.CI.indexOf("abc", "", 9));
            show("Strings.CS.indexOf(\"abc\", \"\", 9)", () -> org.apache.commons.lang3.Strings.CS.indexOf("abc", "", 9));
            show("StringUtils.indexOfIgnoreCase(\"abc\", \"\", 9), for reference", () -> org.apache.commons.lang3.StringUtils.indexOfIgnoreCase("abc", "", 9));
        }

        if (on.test(21)) {
            System.out.println();
            System.out.println("21. WordUtils.wrap(\"Click here to jump to the commons website - https://commons.apache.org\", 20, \"\\n\", true): "
                    + "the javadoc gives the last two lines as \"https://commons.apach\" and \"e.org\"");
            final String input = "Click here to jump to the commons website - https://commons.apache.org";
            show("Commons Lang's text.WordUtils", () -> quoted(org.apache.commons.lang3.text.WordUtils.wrap(input, 20, "\n", true)));
            if (others) {
                show("Commons Text's WordUtils", () -> quoted(org.apache.commons.text.WordUtils.wrap(input, 20, "\n", true)));
            }
        }
    }
}
