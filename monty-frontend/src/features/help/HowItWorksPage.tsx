import { useEffect, type ReactNode } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { Box, Container, Stack, Text } from '@mantine/core';
import { PageHeader, Section } from '../../ui';

/** One explained number: what it is called on screen, how it is computed, what it means. */
function Rule({ name, formula, children }: { name: string; formula?: string; children?: ReactNode }) {
  return (
    <Stack gap={4} py={10} style={{ borderTop: '0.5px solid var(--monty-separator)' }}>
      <Text fw={600}>{name}</Text>
      {formula && (
        <Box px={10} py={6} style={{ background: 'var(--monty-surface-2)', borderRadius: 8 }}>
          <Text size="sm" className="monty-tabular" style={{ fontFamily: 'ui-monospace, SFMono-Regular, Menlo, monospace' }}>{formula}</Text>
        </Box>
      )}
      {children && <Text size="sm" style={{ color: 'var(--monty-subtitle)' }}>{children}</Text>}
    </Stack>
  );
}

function Block({ id, title, intro, children }: { id: string; title: string; intro?: string; children: ReactNode }) {
  return (
    <Box id={id} style={{ scrollMarginTop: 16 }}>
      <Section title={title} padded>
        {intro && <Text size="sm" mb={6}>{intro}</Text>}
        {children}
      </Section>
    </Box>
  );
}

/** «Как считает Монти»: every number on the money screens, in words and formulas. */
export function HowItWorksPage() {
  const navigate = useNavigate();
  const { hash } = useLocation();

  useEffect(() => {
    if (hash) document.getElementById(hash.slice(1))?.scrollIntoView({ block: 'start' });
  }, [hash]);

  return (
    <Container size="sm" pb="var(--monty-page-pb)">
      <PageHeader title="Как считает Монти" onBack={() => navigate(-1)} />
      <Stack gap="lg" mt="sm">
        <Block id="period" title="Период"
          intro="Всё считается не по календарным месяцам, а от зарплаты до зарплаты.">
          <Rule name="Период" formula="день зарплаты … день перед следующей зарплатой">
            Дни — по времени Алматы: трата в 02:00 в день зарплаты уже в новом периоде. Если зарплата
            приходит 31-го, а в месяце 30 дней, период начинается в последний день месяца.
          </Rule>
          <Rule name="Смена дня зарплаты">
            Новый день действует со следующей зарплаты. Прошлые периоды остаются со своими границами.
          </Rule>
        </Block>

        <Block id="budget" title="Бюджет"
          intro="Бюджет — это план: доход раздаётся по категориям, у каждой категории лимит на период.">
          <Rule name="Ожидаемый доход">
            Сколько приходит за период — вводите в Настройках. Нужен только для строки «Не распределено».
          </Rule>
          <Rule name="План трат" formula="сумма лимитов «Базы» + «Комфорта»">
            Главное число: от него считаются «Осталось» и «Можно потратить сегодня».
          </Rule>
          <Rule name="План накоплений" formula="сумма лимитов «Накоплений»">
            Сколько собираетесь откладывать с каждой зарплаты.
          </Rule>
          <Rule name="Не распределено" formula="доход − план трат − план накоплений">
            Деньги без плана. Если плюс — их стоит сразу перевести в накопления, иначе они незаметно
            растворятся в тратах. Если минус — план больше дохода.
          </Rule>
          <Rule name="Изменили лимит">
            Новый лимит действует с текущего периода. Прошлые периоды остаются со своими лимитами.
          </Rule>
          <Rule name="Категория без лимита">
            Её траты всё равно уменьшают остаток плана: деньги потрачены, даже если лимита не было.
          </Rule>
        </Block>

        <Block id="home" title="Главная">
          <Rule name="Потрачено" formula="все расходы «Базы» и «Комфорта» за период">
            Переводы в накопления — не траты. Отложенные (скрытые) траты не учитываются нигде, пока
            вы их не раскроете.
          </Rule>
          <Rule name="Осталось" formula="план трат − потрачено" />
          <Rule name="Можно потратить сегодня" formula="остаток на утро ÷ дней до конца периода">
            Лимит дня фиксируется в начале дня, сегодняшний день считается. Всё потраченное сегодня
            вычитается из него. Перерасход сегодня уменьшит лимит следующих дней, экономия — увеличит.
            Пример: план 300 000 ₸, потрачено 120 000 ₸, осталось 180 000 ₸ и 12 дней → 15 000 ₸ в день.
          </Rule>
          <Rule name="Полоска и черта на ней">
            Полоска — какая доля плана потрачена, черта — какая доля периода прошла. Темп в норме,
            если они расходятся не больше чем на 5 процентных пунктов.
          </Rule>
          <Rule name="Цель: накоплено" formula="все переводы в «Накопления» за всё время" />
          <Rule name="Цель: откладывать в месяц" formula="(цель − накоплено) ÷ месяцев до даты цели" />
        </Block>

        <Block id="analytics" title="Анализ">
          <Rule name="Расходы, Доходы, Отложено">
            Расходы — категории «Базы» и «Комфорта», Доходы — категории дохода, Отложено — переводы
            в «Накопления».
          </Rule>
          <Rule name="Норма сбережений" formula="(доходы − расходы) ÷ доходы">
            Какая доля дохода не потрачена — и переведённое в накопления, и оставшееся на карте.
            Без записанного дохода не считается: вносите зарплату, когда она приходит.
          </Rule>
          <Rule name="Сравнение с прошлым периодом">
            Пока период идёт, он сравнивается с тем же днём прошлого периода: пятый день с пятым,
            а не с целым месяцем. Закрытые периоды сравниваются целиком.
          </Rule>
          <Rule name="Прогноз на период" formula="потрачено ÷ прошедших дней × дней в периоде">
            Прямая линия от сегодняшнего темпа. Если крупные платежи (аренда, кредит) приходятся на
            начало периода, в первые дни прогноз завышен.
          </Rule>
          <Rule name="Правило 50/30/20">
            Доля дохода на «Базу», «Комфорт» и «Накопления» против ориентира 50 / 30 / 20.
            Это ориентир, а не закон.
          </Rule>
          <Rule name="Регулярные платежи">
            Найдены по похожим суммам и комментариям за последние полгода. Еженедельные переводятся
            в месяц как × 4,33 (52 недели ÷ 12).
          </Rule>
        </Block>
      </Stack>
    </Container>
  );
}
