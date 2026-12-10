# API Manual

For developers of clients and processing pipelines that read or import data
through the PeopleGatorApp HTTP API, such as the
[PeopleGator](https://github.com/LIBCAS/PeopleGator) processing tool.

| Page | Read it for |
| --- | --- |
| [API overview](../API.md) | Authentication, scopes, resources, pagination, batches, errors and import order |
| [API keys](../API_KEYS.md) | Authenticating pipelines with registered API keys |
| [Search filters](../SEARCH_FILTERS.md) | Every `filter.*`, `query.*` and sort parameter, ranking and paging |
| [Entity processing filters](../ENTITY_PROCESSING_FILTERS.md) | Filtering identities by who changed them, with which key and when |
| [Person portraits](../PERSON_THUMBNAILS.md) | How a person's portrait is chosen, stored and changed |
| [Aligned face crops](../ALIGNED_FACE_CROPS.md) | The aligned face-crop image endpoint |

The running service documents every endpoint at `/docs` and `/redoc` and serves
its OpenAPI schema at `/openapi.json`. The data model behind the API is described
in the Developer Manual's [Database](../DATABASE.md) page.
