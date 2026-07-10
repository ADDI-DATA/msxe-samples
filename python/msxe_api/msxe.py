import zeep
from zeep.cache import InMemoryCache
from requests import Session
from pathlib import Path
from lxml import etree


WSDL_DIR = Path(__file__).resolve().parent / "wsdl"

# The MSX-E WSDLs import the SOAP 1.1 encoding schema by its canonical remote
# URL (schemaLocation="http://schemas.xmlsoap.org/soap/encoding/"). Fetching it
# at load time makes WSDL parsing depend on outbound internet access, which
# fails on locked-down / proxied corporate networks. We bundle the schema next
# to the WSDLs and pre-seed zeep's transport cache with it so the load is fully
# offline and deterministic.
SOAP_ENCODING_URL = "http://schemas.xmlsoap.org/soap/encoding/"
_SOAP_ENCODING_XSD = WSDL_DIR / "soap_encoding.xsd"


def _build_transport():
    """Build a zeep Transport that never touches the network for the WSDL.

    - trust_env=False keeps SOAP calls off the system/registry proxy so that
      requests to the MSX-E on the local network go direct.
    - the cache is pre-seeded with the bundled SOAP encoding schema, so the
      remote schemaLocation import is served locally instead of fetched.
    """
    session = Session()
    session.trust_env = False
    cache = InMemoryCache()
    if _SOAP_ENCODING_XSD.exists():
        cache.add(SOAP_ENCODING_URL, _SOAP_ENCODING_XSD.read_bytes())
    return zeep.transports.Transport(session=session, cache=cache)


def _is_xml(obj):
    """Check if an object is a raw lxml XML element."""
    return isinstance(obj, etree._Element)


def _xml_local_name(element):
    """Return the local tag name of an XML element (strip namespace)."""
    return etree.QName(element.tag).localname


def _xml_find(element, tag):
    """Find a direct child element by local tag name."""
    for child in element:
        if _xml_local_name(child) == tag:
            return child
    return None


def resp_get_int(response, name):
    """Extract an integer field from a SOAP response.

    Handles zeep-deserialized values, raw lxml elements, and
    dict-like zeep ComplexType objects.
    """
    val = getattr(response, name, None)
    if val is None and _is_xml(response):
        val = _xml_find(response, name)
    if val is None:
        return 0
    if _is_xml(val):
        return int(val.text) if val.text is not None else 0
    return int(val)


def resp_get_float(response, name):
    """Extract a float field from a SOAP response."""
    val = getattr(response, name, None)
    if val is None and _is_xml(response):
        val = _xml_find(response, name)
    if val is None:
        return 0.0
    if _is_xml(val):
        return float(val.text) if val.text is not None else 0.0
    return float(val)


def resp_get_float_array(response, name):
    """Extract a list of floats from a SOAP response array field.

    Handles zeep lists, lists of lxml <item> elements, and XML elements
    with <item> children.
    """
    val = getattr(response, name, None)
    if val is None and _is_xml(response):
        val = _xml_find(response, name)
    if val is None:
        return []
    if isinstance(val, list):
        result = []
        for item in val:
            if _is_xml(item):
                if item.text is not None:
                    result.append(float(item.text))
            else:
                result.append(float(item))
        return result
    if _is_xml(val):
        return [float(item.text) for item in val if item.text is not None]
    return list(val)


def resp_get_int_array(response, name):
    """Extract a list of ints from a SOAP response array field."""
    val = getattr(response, name, None)
    if val is None and _is_xml(response):
        val = _xml_find(response, name)
    if val is None:
        return []
    if isinstance(val, list):
        result = []
        for item in val:
            if _is_xml(item):
                if item.text is not None:
                    result.append(int(item.text))
            else:
                result.append(int(item))
        return result
    if _is_xml(val):
        return [int(item.text) for item in val if item.text is not None]
    return list(val)


def resp_get_bytes(response, name):
    """Extract a byte array field from a SOAP response.

    Handles:
      - zeep arrays (list of ints)
      - list of lxml <item> elements (partial deserialization)
      - XML element with <item> children
    """
    val = getattr(response, name, None)
    if val is None and _is_xml(response):
        val = _xml_find(response, name)
    if val is None:
        return b""
    # List of items (could be ints or XML elements)
    if isinstance(val, list):
        items = []
        for item in val:
            if _is_xml(item):
                if item.text is not None:
                    items.append(int(item.text))
            else:
                items.append(int(item))
        return bytes(items)
    # Single XML element with <item> children
    if _is_xml(val):
        items = [int(item.text) for item in val if item.text is not None]
        return bytes(items)
    # Already bytes or bytearray
    return bytes(val)


class MSXEError(Exception):
    """Raised when a SOAP call returns a non-zero error code."""

    def __init__(self, function_name, return_value, syserrno):
        self.function_name = function_name
        self.return_value = return_value
        self.syserrno = syserrno
        super().__init__(
            f"{function_name} failed: iReturnValue={return_value}, syserrno={syserrno}"
        )


class MSXEClient:
    """Low-level SOAP client for an MSX-E device.

    Wraps zeep to handle WSDL loading, binding resolution, and service
    creation for any MSX-E module type.

    Args:
        address: IP address of the MSX-E device (e.g. "192.168.1.100").
        port: SOAP server port (default 5555).
        wsdl_name: WSDL file stem to load (e.g. "MSXE1516", "MXCommon").
        wsdl_path: Full path to a WSDL file. Overrides *wsdl_name* when given.
    """

    def __init__(self, address, port=5555, wsdl_name="MSXE1516", wsdl_path=None):
        self.address = address
        self.port = int(port)

        if wsdl_path is not None:
            self._wsdl_path = Path(wsdl_path)
        else:
            self._wsdl_path = WSDL_DIR / f"{wsdl_name}.wsdl"

        if not self._wsdl_path.exists():
            raise FileNotFoundError(f"WSDL file not found: {self._wsdl_path}")

        self._wsdl_name = self._wsdl_path.stem

        # Bypass corporate proxy and serve the SOAP encoding schema from the
        # bundled local copy — otherwise zeep/requests route all HTTP traffic
        # (SOAP calls to the local MSX-E and the WSDL's remote schema import)
        # through the system proxy, causing timeouts or NTLM 401 errors.
        transport = _build_transport()
        self._client = zeep.Client(str(self._wsdl_path), transport=transport)

        binding = f"{{http://tempuri.org/{self._wsdl_name}.xsd}}{self._wsdl_name}"
        soap_address = f"http://{self.address}:{self.port}"
        self._service = self._client.create_service(binding, soap_address)

    @property
    def service(self):
        """Direct access to the underlying zeep service proxy."""
        return self._service

    def call(self, operation, *args, **kwargs):
        """Call a SOAP operation by name and return the raw zeep response."""
        func = getattr(self._service, operation)
        return func(*args, **kwargs)

    @staticmethod
    def check_response(response, operation_name="operation"):
        """Validate a DefaultResponse and raise MSXEError on failure.

        Handles both zeep-deserialized objects and raw lxml XML elements
        (which zeep returns when SOAP encoding schemas cannot be fetched).

        Returns the response unchanged on success.
        """
        # Try to locate the DefaultResponse (sResponse sub-object or flat)
        s_resp = getattr(response, "sResponse", None)
        if s_resp is not None:
            ret = resp_get_int(s_resp, "iReturnValue")
            err = resp_get_int(s_resp, "syserrno")
        elif hasattr(response, "iReturnValue") or (
            _is_xml(response) and _xml_find(response, "iReturnValue") is not None
        ):
            ret = resp_get_int(response, "iReturnValue")
            err = resp_get_int(response, "syserrno")
        else:
            return response

        if ret != 0:
            raise MSXEError(operation_name, ret, err)
        return response

    def __repr__(self):
        return (
            f"MSXEClient(address={self.address!r}, port={self.port}, "
            f"wsdl={self._wsdl_name!r})"
        )
