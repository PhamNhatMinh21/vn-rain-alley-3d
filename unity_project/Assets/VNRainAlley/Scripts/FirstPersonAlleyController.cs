using UnityEngine;

/// <summary>
/// First-Person controller for "Goc Hem Nho Viet Nam Sau Con Mua Chieu"
/// Controls:
///   WASD  - Move around alley & cafe
///   Shift - Walk faster
///   Mouse - Look around (ESC to unlock cursor, Left Click to re-lock)
///   E     - Open/Close end-of-alley door or toggle Cafe Lights when looking nearby
///   F     - Toggle handheld flashlight
/// </summary>
[RequireComponent(typeof(CharacterController))]
public class FirstPersonAlleyController : MonoBehaviour
{
    public float walkSpeed = 2.6f;
    public float runSpeed = 4.6f;
    public float mouseSensitivity = 2.0f;
    public float gravity = -18f;
    public float interactDistance = 3.2f;

    public Transform playerCamera;
    public Light flashlight;

    // Interactive scene references wired automatically by AutoSetupVNRainAlley
    public Transform interactiveEndDoor;
    public Light[] cafeLights;

    private CharacterController cc;
    private float pitch = 0f;
    private float verticalVel = 0f;
    private float bobTimer = 0f;
    private Vector3 camBaseLocalPos;

    private bool doorOpen = false;
    private float doorCurrentAngle = 0f;
    private bool cafeLightsOn = true;
    private string currentPrompt = "";

    void Start()
    {
        cc = GetComponent<CharacterController>();
        if (playerCamera == null)
        {
            Camera c = GetComponentInChildren<Camera>();
            if (c != null) playerCamera = c.transform;
        }
        if (playerCamera != null) camBaseLocalPos = playerCamera.localPosition;
        LockCursor(true);
    }

    void LockCursor(bool locked)
    {
        Cursor.lockState = locked ? CursorLockMode.Locked : CursorLockMode.None;
        Cursor.visible = !locked;
    }

    void Update()
    {
        if (Input.GetKeyDown(KeyCode.Escape)) LockCursor(false);
        if (Cursor.lockState != CursorLockMode.Locked && Input.GetMouseButtonDown(0)) LockCursor(true);

        if (Cursor.lockState == CursorLockMode.Locked && playerCamera != null)
        {
            float mx = Input.GetAxis("Mouse X") * mouseSensitivity;
            float my = Input.GetAxis("Mouse Y") * mouseSensitivity;
            transform.Rotate(Vector3.up * mx);
            pitch = Mathf.Clamp(pitch - my, -80f, 80f);
            playerCamera.localRotation = Quaternion.Euler(pitch, 0f, 0f);
        }

        // Movement
        float h = Input.GetAxis("Horizontal");
        float v = Input.GetAxis("Vertical");
        Vector3 move = (transform.right * h + transform.forward * v);
        if (move.sqrMagnitude > 1f) move.Normalize();
        float spd = Input.GetKey(KeyCode.LeftShift) ? runSpeed : walkSpeed;

        if (cc.isGrounded && verticalVel < 0f) verticalVel = -2f;
        verticalVel += gravity * Time.deltaTime;
        Vector3 velocity = move * spd + Vector3.up * verticalVel;
        cc.Move(velocity * Time.deltaTime);

        // Subtle realistic walking head-bob
        if (playerCamera != null)
        {
            if (move.sqrMagnitude > 0.05f && cc.isGrounded)
            {
                bobTimer += Time.deltaTime * (Input.GetKey(KeyCode.LeftShift) ? 10.5f : 7.5f);
                float bobOffset = Mathf.Sin(bobTimer) * 0.025f;
                playerCamera.localPosition = camBaseLocalPos + new Vector3(0f, bobOffset, 0f);
            }
            else
            {
                playerCamera.localPosition = Vector3.Lerp(playerCamera.localPosition, camBaseLocalPos, Time.deltaTime * 8f);
            }
        }

        // Flashlight (F)
        if (Input.GetKeyDown(KeyCode.F) && flashlight != null)
        {
            flashlight.enabled = !flashlight.enabled;
        }

        // Context interaction (E)
        UpdateInteraction();

        // Smooth door animation
        if (interactiveEndDoor != null)
        {
            float target = doorOpen ? 92f : 0f;
            doorCurrentAngle = Mathf.Lerp(doorCurrentAngle, target, Time.deltaTime * 4.5f);
            interactiveEndDoor.localRotation = Quaternion.Euler(0f, doorCurrentAngle, 0f);
        }
    }

    void UpdateInteraction()
    {
        currentPrompt = "";
        if (playerCamera == null) return;

        // Check proximity to End Door
        if (interactiveEndDoor != null)
        {
            float dDoor = Vector3.Distance(playerCamera.position, interactiveEndDoor.position + new Vector3(0.45f, 1.0f, 0f));
            if (dDoor < interactDistance)
            {
                currentPrompt = doorOpen ? "[E] Đóng cửa cuối hẻm" : "[E] Mở cửa cuối hẻm";
                if (Input.GetKeyDown(KeyCode.E)) doorOpen = !doorOpen;
                return;
            }
        }

        // Check proximity to Cafe Lightbox / Cafe entrance (Unity coords around (-1.5, 1.6, 3.2))
        Vector3 cafeSpot = new Vector3(-1.5f, 1.6f, 3.2f);
        if (Vector3.Distance(playerCamera.position, cafeSpot) < 3.4f)
        {
            currentPrompt = cafeLightsOn ? "[E] Tắt đèn quán cà phê" : "[E] Bật đèn quán cà phê";
            if (Input.GetKeyDown(KeyCode.E))
            {
                cafeLightsOn = !cafeLightsOn;
                if (cafeLights != null)
                {
                    foreach (var l in cafeLights)
                        if (l != null) l.enabled = cafeLightsOn;
                }
            }
        }
    }

    void OnGUI()
    {
        // Minimal clean crosshair dot
        float cx = Screen.width * 0.5f;
        float cy = Screen.height * 0.5f;
        GUI.color = new Color(1f, 1f, 1f, 0.72f);
        GUI.Box(new Rect(cx - 2, cy - 2, 4, 4), GUIContent.none);

        // Top-left subtle controls hint
        GUIStyle hint = new GUIStyle(GUI.skin.label)
        {
            fontSize = 13,
            normal = { textColor = new Color(0.92f, 0.94f, 0.98f, 0.85f) }
        };
        GUI.Label(new Rect(14, 12, 520, 44), "WASD: Di chuyển | Chuột: Nhìn | Shift: Đi nhanh | E: Tương tác | F: Đèn pin | ESC: Con trỏ", hint);

        // Center interaction prompt
        if (!string.IsNullOrEmpty(currentPrompt))
        {
            GUIStyle promptStyle = new GUIStyle(GUI.skin.box)
            {
                fontSize = 16,
                fontStyle = FontStyle.Bold,
                alignment = TextAnchor.MiddleCenter,
                normal = { textColor = new Color(1f, 0.92f, 0.65f, 1f) }
            };
            GUI.Box(new Rect(cx - 140, cy + 28, 280, 34), currentPrompt, promptStyle);
        }
    }
}
