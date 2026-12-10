"""Reproduce the unresolved temporal-ambiguity release finding."""

import asyncio
from datetime import UTC, datetime, timedelta

import cogkura
from cogkura import Memory, ObservationInput


async def main() -> None:
    m = Memory()
    t = datetime(2026, 1, 1, tzinfo=UTC)
    await m.observe(
        ObservationInput(
            tenant_id="ambiguous",
            subject_id="project",
            source_namespace="test",
            source_record_id="one",
            content="We use PostgreSQL before the migration.",
            observed_at=t,
        )
    )
    await m.process(tenant_id="ambiguous", subject_id="project", as_of=t)
    q = "What database do we use before the migration?"
    c = await m.prepare_context(
        q, tenant_id="ambiguous", subject_id="project", as_of=t + timedelta(minutes=1)
    )
    print(
        "version",
        cogkura.__version__,
        "flags",
        [f.value for f in c.assessment.flags],
        "results",
        [(i.memory.statement, i.reason) for i in c.recall_results],
    )


if __name__ == "__main__":
    asyncio.run(main())
